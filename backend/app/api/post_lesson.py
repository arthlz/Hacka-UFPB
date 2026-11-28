"""Entrada pós-aula do professor: relato por texto ou fala, o que foi aplicado e o PEI."""

import re
from time import perf_counter
from typing import Literal

from fastapi import APIRouter, File, Form, Header, Query, Request, UploadFile
from pydantic import Field
from starlette.concurrency import run_in_threadpool

from app.agents import post_lesson as agent
from app.api.planning import page, revalidated, sanitized
from app.api.storage import fingerprint, lookup_key, require, save_key
from app.common import ApiProblem, new_id, now
from app.db import repositories
from app.observability.metrics import metrics
from app.privacy_gate.alias_registry import SessionAliasRegistry
from app.privacy_gate.anonymizer import scrub
from app.privacy_gate.service import file_bytes, save_audit
from app.schemas.base import BaseModel
from app.schemas.planning import Long
from app.schemas.post_lesson import (
    Account,
    AdaptationOutcome,
    PostLessonRecord,
    PostLessonSynthesis,
    StudentParticipation,
    Transcript,
)

router = APIRouter(prefix="/api")

MAX_ACCOUNT = 8000
UNLINKED = re.compile(r"\[PESSOA(?:_\d+)?\]")


class NarrativeRegistry(SessionAliasRegistry):
    """Detecção de material do aluno, com tokens que não disputam letra com perfis.

    O sistema não guarda nomes civis, então não sabe quem é a pessoa citada no relato.
    Ela vira [PESSOA_n]; só o professor a liga a um perfil, pelo pseudônimo.
    """

    def __init__(self):
        super().__init__(scope="student")

    def assign(self, raw, kind, **options):
        kind = "person" if kind in ("student", "peer") else kind
        return super().assign(raw, kind, **options)


class PostLessonInput(BaseModel):
    account: str | None = Field(None, max_length=MAX_ACCOUNT)
    account_source: Account = "TEXT"
    transcript: Transcript | None = None
    reviewed: bool = False
    actual_duration_minutes: int | None = Field(None, ge=1, le=300)
    not_covered_pages: list[int] = Field(default_factory=list, max_length=25)
    unforeseen: Long | None = None
    adaptations: list[AdaptationOutcome] = Field(default_factory=list, max_length=60)
    participation: list[StudentParticipation] = Field(
        default_factory=list, max_length=10
    )


class DecisionInput(BaseModel):
    decision: Literal["APPROVED", "REJECTED"]


def unlinked(text):
    return sorted(set(UNLINKED.findall(text or "")))


def saved(record, status="ok"):
    return {
        "schema_version": "1.0",
        "record": record,
        "pei_generation": {"status": status, "is_fallback": status != "ok"},
    }


async def propose(state, simulation, record):
    """Sugestões para o PEI. Se o agente falhar, o relato do professor é gravado assim mesmo."""
    plan = simulation["judge_output"]["page_by_page_plan"]
    payload = {
        "students": [
            {"id": s["id"], "pseudonym": s["pseudonym"]} for s in simulation["students"]
        ],
        "adaptations": {
            a["id"]: {
                "action_title": a["action_title"],
                "page_index": p["page_index"],
                "target_pseudonyms": a["target_pseudonyms"],
            }
            for p in plan
            for a in p["micro_adaptations"]
        },
        "record": record.model_dump(
            mode="json", include={"account", "adaptations", "participation"}
        ),
    }
    try:
        synthesis = await state.provider.generate(
            PostLessonSynthesis, payload, agent.suggest
        )
    except Exception:
        metrics.inc("llm_fallback_total", {"agent": "post_lesson"})
        return [], "failed"
    return synthesis.suggestions, "ok"


@router.post("/simulations/{sid}/post-lesson/preview")
async def preview(
    request: Request,
    sid: str,
    account: str = Form("", max_length=MAX_ACCOUNT),
    audio_file: UploadFile | None = File(None),
):
    """Transcreve a fala, se houver, e mostra o relato pseudonimizado antes de salvar."""
    data = await file_bytes(audio_file) if audio_file else None
    if (data is None) == (not account.strip()):
        raise repositories.invalid("Envie o relato por texto ou por áudio.")
    async with request.app.state.db.connection() as conn:
        await repositories.get_simulation(conn, sid)
    transcript = None
    if data is not None:
        begin = perf_counter()
        speech = await run_in_threadpool(request.app.state.transcriber.transcribe, data)
        metrics.observe("transcription_latency_ms", (perf_counter() - begin) * 1000)
        # A transcrição crua vive só nesta requisição.
        account = speech.text[:MAX_ACCOUNT]
        transcript = Transcript(
            duration_s=round(speech.duration_s, 1),
            language=speech.language,
            transcriber=speech.transcriber,
        )
    audit = scrub(account, NarrativeRegistry())
    return {
        "schema_version": "1.0",
        "account_source": "AUDIO" if transcript else "TEXT",
        "transcript": transcript,
        "privacy": audit,
        "unlinked_mentions": unlinked(audit.sanitized_text),
    }


@router.post("/simulations/{sid}/post-lesson", status_code=201)
async def create(
    request: Request,
    sid: str,
    form: PostLessonInput,
    idempotency_key: str | None = Header(None),
):
    state = request.app.state
    sig = fingerprint([sid, form.model_dump(mode="json")])
    tree, audit = sanitized(
        form.model_dump(mode="json", exclude={"reviewed"}), NarrativeRegistry()
    )
    clean = revalidated(PostLessonInput, tree)
    notes = [entry.note for entry in form.adaptations + form.participation]
    async with state.db.connection() as conn:
        simulation = await repositories.get_simulation(conn, sid)
        if await lookup_key(conn, "post_lesson", idempotency_key, sig):
            return saved(await repositories.get_post_lesson(conn, sid))
        if any([form.account, form.unforeseen, *notes]) and not form.reviewed:
            raise ApiProblem(
                409,
                "PRIVACY_REVIEW_REQUIRED",
                "Confira o relato pseudonimizado e confirme a revisão.",
            )
        record = repositories.checked_post_lesson(
            simulation,
            PostLessonRecord(
                id=new_id("plr"),
                simulation_id=sid,
                **clean.model_dump(exclude={"reviewed"}),
                unlinked_mentions=unlinked(clean.account),
                anonymization_audit_id=audit.audit_id,
                created_at=now(),
            ),
        )
        if await repositories.find_post_lesson(conn, sid):
            raise repositories.conflict(
                "Esta aula já tem um registro. Remova-o para registrar de novo."
            )
    # O agente roda fora da transação de escrita para não segurar o banco.
    drafts, status = await propose(state, simulation, record)
    async with state.db.connection() as conn:
        await conn.execute("BEGIN IMMEDIATE")
        await save_audit(conn, audit, "post_lesson")
        record = await repositories.create_post_lesson(conn, simulation, record, drafts)
        await save_key(conn, "post_lesson", idempotency_key, sig, record.id)
    metrics.inc(
        "post_lesson_total",
        {"applied_adaptation": str(record.applied_any_adaptation).lower()},
    )
    return saved(record, status)


@router.get("/simulations/{sid}/post-lesson")
async def get_record(request: Request, sid: str):
    async with request.app.state.db.connection() as conn:
        await repositories.get_simulation(conn, sid)
        return await repositories.get_post_lesson(conn, sid)


@router.delete("/simulations/{sid}/post-lesson")
async def delete_record(request: Request, sid: str):
    async with request.app.state.db.connection() as conn:
        await repositories.get_simulation(conn, sid)
        await repositories.delete_post_lesson(
            conn, await repositories.get_post_lesson(conn, sid)
        )
    return {"schema_version": "1.0", "deleted": True}


@router.post("/pei-suggestions/{suggestion_id}/decision")
async def decide(request: Request, suggestion_id: str, form: DecisionInput):
    async with request.app.state.db.connection() as conn:
        await conn.execute("BEGIN IMMEDIATE")
        return await repositories.decide_suggestion(conn, suggestion_id, form.decision)


@router.get("/students/{student_id}/pei-updates")
async def pei_updates(
    request: Request,
    student_id: str,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    """PEI vivo do estudante: só o que o professor aprovou, em ordem de decisão."""
    async with request.app.state.db.connection() as conn:
        await require(conn, "students", student_id)
        return page(await repositories.pei_updates(conn, student_id), limit, offset)
