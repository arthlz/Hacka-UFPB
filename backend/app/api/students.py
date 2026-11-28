import hashlib
import json
from typing import Annotated

from fastapi import APIRouter, File, Form, Header, Request, UploadFile
from pydantic import Field, TypeAdapter

from app.agents.gap_extractor import gaps
from app.agents.teacher_profile import merged
from app.api.storage import fingerprint, lookup_key, require, save_key
from app.common import ApiProblem, new_id, now
from app.db.gamification import game_summary, get_or_create_profile
from app.privacy_gate.alias_registry import index_of, letters
from app.privacy_gate.anonymizer import ensure_safe, scrub
from app.privacy_gate.service import file_bytes, review, save_audit
from app.schemas.base import BaseModel
from app.schemas.planning import Long, Short
from app.schemas.student import StudentProfile, TechnicalGapMap

router = APIRouter(prefix="/api/students")

Items = Annotated[list[Short], Field(max_length=12)]
NO_PROFILE = "Acompanhamento pedagógico"
REVIEW_REQUIRED = "Revise o preview de privacidade antes de salvar."


class StudentUpdate(BaseModel):
    """Campo nulo mantém o que o perfil já tem. O nome nunca é gravado."""

    student_name: Short = ""
    cognitive_profile: Short | None = None
    teacher_observations: Long | None = None
    sensory_triggers: Items | None = None
    mastered_skills: Items | None = None
    barriers: Items | None = None
    supports: Items | None = None
    reviewed: bool = False


def items(raw, label):
    try:
        return [text for text in TypeAdapter(Items).validate_json(raw) if text.strip()]
    except ValueError:
        raise ApiProblem(
            422, "VALIDATION_ERROR", f"Envie {label} como lista de textos curtos."
        ) from None


def own_index(body):
    return index_of(body["pseudonym"].removeprefix("[ALUNO_").removesuffix("]"))


async def next_index(conn):
    # Inclui exclusões para nunca reatribuir o pseudônimo de um perfil.
    return (await conn.execute_fetchall("SELECT count(*) FROM students"))[0][0]


@router.post("/preview-privacy")
async def preview(
    request: Request,
    teacher_observations: str = Form("", max_length=4000),
    exam_file: UploadFile | None = File(None),
    student_name: str = Form("", max_length=300),
    student_id: str = Form("", max_length=100),
    cognitive_profile: str = Form("", max_length=300),
    sensory_triggers: str = Form("[]", max_length=4000),
    mastered_skills: str = Form("[]", max_length=4000),
    barriers: str = Form("[]", max_length=4000),
    supports: str = Form("[]", max_length=4000),
):
    lists = {
        "sensory_triggers": items(sensory_triggers, "os gatilhos"),
        "mastered_skills": items(mastered_skills, "o que o aluno já faz"),
        "barriers": items(barriers, "as barreiras"),
        "supports": items(supports, "os apoios"),
    }
    data = await file_bytes(exam_file) if exam_file else None
    async with request.app.state.db.connection() as conn:
        # Na edição, o pseudônimo é o que o perfil já tem.
        index = (
            own_index(await require(conn, "students", student_id))
            if student_id
            else await next_index(conn)
        )
    registry, audit, pages = await review(teacher_observations, data, index, student_name)
    return {
        "schema_version": "1.0",
        "privacy": audit,
        "pseudonym": f"[ALUNO_{letters(index)}]",
        # Como cada campo fica depois da retirada de nomes e documentos.
        "fields": {
            "cognitive_profile": scrub(cognitive_profile, registry).sanitized_text,
            "teacher_observations": audit.sanitized_text,
            **{
                key: [scrub(text, registry).sanitized_text for text in values]
                for key, values in lists.items()
            },
        },
        "exam_preview": {
            "pages": [
                {
                    "page_index": i,
                    "sanitized_text": p.sanitized_text,
                    "text_quality": "GOOD" if len(p.sanitized_text) >= 30 else "POOR",
                    "has_pii_header": bool(p.entities_removed),
                    "entities_removed": [
                        entity.model_dump() for entity in p.entities_removed
                    ],
                    "entity_counts": p.entity_counts,
                }
                for i, p in enumerate(pages, 1)
            ]
        },
    }


@router.post("", status_code=201)
async def create_student(
    request: Request,
    classroom_id: str = Form(..., max_length=100),
    cognitive_profile: str = Form("", max_length=300),
    teacher_observations: str = Form("", max_length=4000),
    sensory_triggers: str = Form("[]", max_length=4000),
    reviewed: bool = Form(False),
    exam_file: UploadFile | None = File(None),
    student_name: str = Form("", max_length=300),
    mastered_skills: str = Form("[]", max_length=4000),
    barriers: str = Form("[]", max_length=4000),
    supports: str = Form("[]", max_length=4000),
    idempotency_key: str | None = Header(None),
):
    try:
        triggers = TypeAdapter(list[str]).validate_json(sensory_triggers)
    except ValueError:
        raise ApiProblem(
            422, "VALIDATION_ERROR", "Envie os gatilhos como lista de textos."
        ) from None
    teacher = {
        "mastered": items(mastered_skills, "o que o aluno já faz"),
        "barriers": items(barriers, "as barreiras"),
        "supports": items(supports, "os apoios"),
    }
    cognitive_profile = cognitive_profile.strip() or NO_PROFILE
    data = await file_bytes(exam_file) if exam_file else None
    sig = fingerprint(
        [
            classroom_id,
            cognitive_profile,
            teacher_observations,
            triggers,
            hashlib.sha256(data).hexdigest() if data is not None else None,
            reviewed,
            student_name,
            teacher,
        ]
    )
    async with request.app.state.db.connection() as conn:
        await conn.execute("BEGIN IMMEDIATE")
        existing = await lookup_key(conn, "students", idempotency_key, sig)
        if existing:
            return json.loads(existing)
        await require(conn, "classrooms", classroom_id)
        index = await next_index(conn)
        registry, audit, pages = await review(
            teacher_observations, data, index, student_name
        )
        profile = scrub(cognitive_profile, registry).sanitized_text
        safe_triggers = [scrub(t, registry).sanitized_text for t in triggers]
        teacher = {
            key: [scrub(text, registry).sanitized_text for text in values]
            for key, values in teacher.items()
        }
        if audit.requires_human_review and not reviewed:
            raise ApiProblem(409, "PRIVACY_REVIEW_REQUIRED", REVIEW_REQUIRED)
        exam_id = new_id("exam") if data else None
        payload = {"exam_id": exam_id, "exam_pages": [p.sanitized_text for p in pages]}
        gap_map = await request.app.state.provider.generate(
            TechnicalGapMap, payload, gaps
        )
        if any(teacher.values()):
            # Sem lista do professor, o mapa da prova fica como o extrator devolveu.
            gap_map = merged(
                gap_map,
                mastered=gap_map.mastered_skills + teacher["mastered"],
                barriers=teacher["barriers"],
                supports=teacher["supports"] or None,
            )
        label = letters(index)
        student = StudentProfile(
            id=new_id("stu"),
            classroom_id=classroom_id,
            pseudonym=f"[ALUNO_{label}]",
            display_label=f"Aluno {label} — {profile}",
            cognitive_profile=profile,
            teacher_observations=audit.sanitized_text,
            sensory_triggers=safe_triggers,
            gap_map=gap_map,
            data_origin="teacher_input",
            is_preset=False,
            created_at=now(),
        )
        ensure_safe(student.model_dump_json())
        await conn.execute(
            "INSERT INTO students(id,body) VALUES(?,?)",
            (student.id, student.model_dump_json()),
        )
        await save_audit(conn, audit, "student")
        response = {
            "schema_version": "1.0",
            "student": student.model_dump(),
            "privacy": audit.model_dump(),
            "gap_extraction": {"status": "ok", "is_fallback": False},
        }
        await save_key(
            conn,
            "students",
            idempotency_key,
            sig,
            json.dumps(response, ensure_ascii=False),
        )
        return response


@router.put("/{student_id}")
async def update_student(request: Request, student_id: str, form: StudentUpdate):
    async with request.app.state.db.connection() as conn:
        await conn.execute("BEGIN IMMEDIATE")
        body = await require(conn, "students", student_id)
        if body["is_preset"]:
            raise ApiProblem(
                409, "CONFLICT", "Os perfis de demonstração são compartilhados."
            )
        student = StudentProfile.model_validate(body)
        registry, audit, _ = await review(
            student.teacher_observations
            if form.teacher_observations is None
            else form.teacher_observations,
            None,
            own_index(body),
            form.student_name,
        )

        def clean(value):
            if value is None:
                return None
            if isinstance(value, str):
                return scrub(value, registry).sanitized_text
            return [scrub(text, registry).sanitized_text for text in value if text.strip()]

        if audit.requires_human_review and not form.reviewed:
            raise ApiProblem(409, "PRIVACY_REVIEW_REQUIRED", REVIEW_REQUIRED)
        profile = clean(form.cognitive_profile)
        if profile is not None:
            student.cognitive_profile = profile.strip() or NO_PROFILE
            student.display_label = (
                f"{student.display_label.partition(' — ')[0]} — {student.cognitive_profile}"
            )
        student.teacher_observations = audit.sanitized_text
        if form.sensory_triggers is not None:
            student.sensory_triggers = clean(form.sensory_triggers)
        student.gap_map = merged(
            student.gap_map,
            mastered=clean(form.mastered_skills),
            barriers=clean(form.barriers),
            supports=clean(form.supports),
        )
        ensure_safe(student.model_dump_json())
        await conn.execute(
            "UPDATE students SET body=? WHERE id=?",
            (student.model_dump_json(), student_id),
        )
        await save_audit(conn, audit, "student")
    return {
        "schema_version": "1.0",
        "student": student.model_dump(),
        "privacy": audit.model_dump(),
    }


@router.delete("/{student_id}")
async def delete_student(request: Request, student_id: str):
    async with request.app.state.db.connection() as conn:
        body = await require(conn, "students", student_id)
        if body["is_preset"]:
            raise ApiProblem(
                409, "CONFLICT", "Os perfis de demonstração são compartilhados."
            )
        await conn.execute(
            "UPDATE students SET deleted_at=? WHERE id=?", (now(), student_id)
        )
    return {"schema_version": "1.0", "deleted": True}


@router.get("/{student_id}/export")
async def export_student(request: Request, student_id: str):
    async with request.app.state.db.connection() as conn:
        return await require(conn, "students", student_id)


@router.get("/{student_id}/game")
async def student_game(request: Request, student_id: str):
    """Perfil de jogo do aluno (Spec 11), para o professor acompanhar o progresso."""
    async with request.app.state.db.connection() as conn:
        body = await require(conn, "students", student_id)
        profile = await get_or_create_profile(conn, student_id)
        summary = await game_summary(conn, student_id)
    return {
        "schema_version": "1.0",
        "student_id": student_id,
        "pseudonym": body.get("pseudonym"),
        "classroom_id": body.get("classroom_id"),
        "profile": profile,
        "summary": summary.model_dump(),
    }
