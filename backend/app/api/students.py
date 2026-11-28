import hashlib
import json

from fastapi import APIRouter, File, Form, Header, Request, UploadFile
from pydantic import TypeAdapter

from app.agents.gap_extractor import gaps
from app.api.storage import fingerprint, lookup_key, require, save_key
from app.common import ApiProblem, new_id, now
from app.privacy_gate.alias_registry import letters
from app.privacy_gate.anonymizer import ensure_safe, scrub
from app.privacy_gate.service import file_bytes, review, save_audit
from app.schemas.student import StudentProfile, TechnicalGapMap

router = APIRouter(prefix="/api/students")


async def next_index(conn):
    # Inclui exclusões para nunca reatribuir o pseudônimo de um perfil.
    return (await conn.execute_fetchall("SELECT count(*) FROM students"))[0][0]


@router.post("/preview-privacy")
async def preview(
    request: Request,
    teacher_observations: str = Form("", max_length=4000),
    exam_file: UploadFile | None = File(None),
):
    data = await file_bytes(exam_file) if exam_file else None
    async with request.app.state.db.connection() as conn:
        index = await next_index(conn)
    _, audit, pages = await review(teacher_observations, data, index)
    return {
        "schema_version": "1.0",
        "privacy": audit,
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
    cognitive_profile: str = Form(..., max_length=300),
    teacher_observations: str = Form("", max_length=4000),
    sensory_triggers: str = Form("[]", max_length=4000),
    reviewed: bool = Form(False),
    exam_file: UploadFile | None = File(None),
    idempotency_key: str | None = Header(None),
):
    try:
        triggers = TypeAdapter(list[str]).validate_json(sensory_triggers)
    except ValueError:
        raise ApiProblem(
            422, "VALIDATION_ERROR", "Envie os gatilhos como lista de textos."
        ) from None
    data = await file_bytes(exam_file) if exam_file else None
    sig = fingerprint(
        [
            classroom_id,
            cognitive_profile,
            teacher_observations,
            triggers,
            hashlib.sha256(data).hexdigest() if data is not None else None,
            reviewed,
        ]
    )
    async with request.app.state.db.connection() as conn:
        await conn.execute("BEGIN IMMEDIATE")
        existing = await lookup_key(conn, "students", idempotency_key, sig)
        if existing:
            return json.loads(existing)
        await require(conn, "classrooms", classroom_id)
        index = await next_index(conn)
        registry, audit, pages = await review(teacher_observations, data, index)
        profile = scrub(cognitive_profile, registry).sanitized_text
        safe_triggers = [scrub(t, registry).sanitized_text for t in triggers]
        if audit.requires_human_review and not reviewed:
            raise ApiProblem(
                409,
                "PRIVACY_REVIEW_REQUIRED",
                "Revise o preview de privacidade antes de salvar.",
            )
        exam_id = new_id("exam") if data else None
        payload = {"exam_id": exam_id, "exam_pages": [p.sanitized_text for p in pages]}
        gap_map = await request.app.state.provider.generate(
            TechnicalGapMap, payload, gaps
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
