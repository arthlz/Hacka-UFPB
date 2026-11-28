import json
from typing import Literal

from fastapi import APIRouter, Header, Request
from fastapi.responses import StreamingResponse
from pydantic import Field, field_validator

from app.agents.jobs import append_event
from app.agents.orchestrator import execute
from app.api.storage import fingerprint, lookup_key, require, save_key
from app.common import ApiProblem, new_id, now
from app.schemas.base import BaseModel

router = APIRouter(prefix="/api/simulations")


class RunInput(BaseModel):
    classroom_id: str
    lesson_id: str
    student_ids: list[str] = Field(min_length=1, max_length=10)
    reviewed: bool = False

    @field_validator("student_ids")
    @classmethod
    def no_duplicates(cls, value):
        if len(set(value)) != len(value):
            raise ValueError("Selecione cada aluno uma vez.")
        return value


class SwitchInput(BaseModel):
    base_simulation_id: str
    target_classroom_id: str
    mode: Literal["full", "judge_only"] = "full"


def accepted(sid, status):
    url = f"/api/simulations/{sid}"
    return {
        "schema_version": "1.0",
        "simulation_id": sid,
        "status": status,
        "events_url": url + "/events",
        "result_url": url,
    }


async def enqueue(state, form, key=None, base=None, reuse=False):
    sig = fingerprint(form.model_dump())
    async with state.db.connection() as conn:
        await conn.execute("BEGIN IMMEDIATE")
        existing = await lookup_key(conn, "simulations", key, sig)
        if existing:
            prior = await require(conn, "simulations", existing)
            return accepted(existing, prior["status"])
        classroom = await require(conn, "classrooms", form.classroom_id)
        lesson = await require(conn, "lessons", form.lesson_id)
        if lesson["anonymization_audit_id"]:
            confirmed = await conn.execute_fetchall(
                "SELECT id FROM lesson_reviews WHERE id=?", (lesson["id"],)
            )
            if not confirmed and not form.reviewed:
                raise ApiProblem(
                    409,
                    "PRIVACY_REVIEW_REQUIRED",
                    "Revise o texto sanitizado da aula e confirme a revisão.",
                )
            await conn.execute(
                "INSERT OR IGNORE INTO lesson_reviews VALUES(?)", (lesson["id"],)
            )
        students = [await require(conn, "students", k) for k in form.student_ids]
        if any(s["classroom_id"] not in (None, classroom["id"]) for s in students):
            raise ApiProblem(422, "VALIDATION_ERROR", "O aluno pertence a outra sala.")
        sid = new_id("sim")
        body = {
            "schema_version": "1.0",
            "id": sid,
            "status": "CREATED",
            "classroom": classroom,
            "students": students,
            "lesson": lesson,
            "parallel_feedback": base["parallel_feedback"] if reuse else None,
            "judge_output": None,
            "telemetry": None,
            "failed_agents": base["failed_agents"] if reuse else [],
            "reused_parallel_feedback": reuse,
            "error": None,
            "created_at": now(),
            "finished_at": None,
        }
        await conn.execute(
            "INSERT INTO simulations VALUES(?,?,?)",
            (sid, "CREATED", json.dumps(body, ensure_ascii=False)),
        )
        await append_event(conn, body, "STATUS_CHANGED", 0, "Simulação aceita.")
        await save_key(conn, "simulations", key, sig, sid)
    state.jobs.start(sid, execute(state, body))
    return accepted(sid, "CREATED")


@router.post("/run", status_code=202)
async def run(
    request: Request, form: RunInput, idempotency_key: str | None = Header(None)
):
    return await enqueue(request.app.state, form, idempotency_key)


@router.post("/switch-context", status_code=202)
async def switch(request: Request, form: SwitchInput):
    async with request.app.state.db.connection() as conn:
        base = await require(conn, "simulations", form.base_simulation_id)
    if base["status"] != "COMPLETED":
        raise ApiProblem(409, "CONFLICT", "Aguarde o plano base ficar pronto.")
    students = [
        s
        for s in base["students"]
        if s["classroom_id"] in (None, form.target_classroom_id)
    ]
    if not students:
        raise ApiProblem(
            409,
            "CONFLICT",
            "Selecione ao menos um perfil compartilhado para comparar as salas.",
        )
    # No modo rápido, reutilizar somente feedback de quem participa do novo cenário.
    ids = [s["id"] for s in students]
    base["parallel_feedback"]["students"] = [
        s for s in base["parallel_feedback"]["students"] if s["student_id"] in ids
    ]
    base["failed_agents"] = [
        a
        for a in base["failed_agents"]
        if a == "class" or a.removeprefix("student:") in ids
    ]
    inputs = RunInput(
        classroom_id=form.target_classroom_id,
        lesson_id=base["lesson"]["id"],
        student_ids=ids,
    )
    return await enqueue(
        request.app.state, inputs, base=base, reuse=form.mode == "judge_only"
    )


@router.get("/{sid}")
async def result(request: Request, sid: str):
    async with request.app.state.db.connection() as conn:
        return await require(conn, "simulations", sid)


@router.get("/{sid}/events")
async def events(request: Request, sid: str, last_event_id: str | None = Header(None)):
    async with request.app.state.db.connection() as conn:
        await require(conn, "simulations", sid)
        cursor = 0
        if last_event_id:
            rows = await conn.execute_fetchall(
                "SELECT seq FROM simulation_events WHERE simulation_id=? AND id=?",
                (sid, last_event_id),
            )
            if not rows:
                raise ApiProblem(422, "VALIDATION_ERROR", "Cursor de eventos inválido.")
            cursor = rows[0][0]
    return StreamingResponse(
        request.app.state.jobs.stream(sid, cursor),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/{sid}/cancel")
async def cancel(request: Request, sid: str):
    state = request.app.state
    async with state.db.connection() as conn:
        body = await require(conn, "simulations", sid)
    if body["status"] == "CANCELLED":
        return accepted(sid, "CANCELLED")
    if not await state.jobs.update(sid, "CANCELLED", 100, "Simulação cancelada."):
        raise ApiProblem(409, "CONFLICT", "A simulação já terminou.")
    task = state.jobs.running.get(sid)
    if task:
        task.cancel()
    return accepted(sid, "CANCELLED")
