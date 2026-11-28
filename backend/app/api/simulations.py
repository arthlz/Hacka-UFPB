import json
from typing import Literal

from fastapi import APIRouter, Header, Query, Request
from fastapi.responses import Response, StreamingResponse
from pydantic import Field, field_validator

from app.agents.jobs import append_event
from app.agents.orchestrator import execute
from app.api.planning import ReferenceInput, planning_snapshot
from app.api.storage import fingerprint, lookup_key, require, save_key
from app.common import ApiProblem, new_id, now
from app.privacy_gate.anonymizer import ensure_safe
from app.schemas.base import BaseModel
from app.schemas.planning import EncounterSetup, PedagogicalIntent

router = APIRouter(prefix="/api/simulations")


class RunInput(BaseModel):
    classroom_id: str
    lesson_id: str
    student_ids: list[str] = Field(min_length=1, max_length=10)
    reviewed: bool = False
    intent: PedagogicalIntent | None = None
    encounter: EncounterSetup | None = None
    references: list[ReferenceInput] = Field(default_factory=list, max_length=5)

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


async def confirm_review(conn, lesson, reviewed):
    if not lesson["anonymization_audit_id"]:
        return
    confirmed = await conn.execute_fetchall(
        "SELECT id FROM lesson_reviews WHERE id=?", (lesson["id"],)
    )
    if not confirmed and not reviewed:
        raise ApiProblem(
            409,
            "PRIVACY_REVIEW_REQUIRED",
            "Revise o texto sanitizado da aula e confirme a revisão.",
        )
    await conn.execute(
        "INSERT OR IGNORE INTO lesson_reviews VALUES(?)", (lesson["id"],)
    )


async def enqueue(state, form, key=None, base=None, reuse=False):
    sig = fingerprint(form.model_dump(mode="json"))
    async with state.db.connection() as conn:
        await conn.execute("BEGIN IMMEDIATE")
        existing = await lookup_key(conn, "simulations", key, sig)
        if existing:
            prior = await require(conn, "simulations", existing)
            return accepted(existing, prior["status"])
        classroom = await require(conn, "classrooms", form.classroom_id)
        lesson = await require(conn, "lessons", form.lesson_id)
        await confirm_review(conn, lesson, form.reviewed)
        students = [await require(conn, "students", k) for k in form.student_ids]
        if any(s["classroom_id"] not in (None, classroom["id"]) for s in students):
            raise ApiProblem(422, "VALIDATION_ERROR", "O aluno pertence a outra sala.")
        planning = await planning_snapshot(
            conn, form, classroom, lesson, students, base
        )
        for material in planning["materials"]:
            if material["role"] == "REFERENCE" and material["kind"] == "LESSON":
                await confirm_review(conn, material["snapshot"], form.reviewed)
        sid = new_id("sim")
        body = {
            "schema_version": "1.0",
            "id": sid,
            "status": "CREATED",
            "students": students,
            "lesson": lesson,
            **planning,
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
            "INSERT INTO simulations(id,status,body) VALUES(?,?,?)",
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


@router.get("")
async def list_simulations(
    request: Request,
    classroom_id: str | None = Query(None),
    lesson_id: str | None = Query(None),
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    cond = ["deleted_at IS NULL"]
    args = []
    if classroom_id:
        cond.append("json_extract(body,'$.classroom.id')=?")
        args.append(classroom_id)
    if lesson_id:
        cond.append("json_extract(body,'$.lesson.id')=?")
        args.append(lesson_id)
    where = " WHERE " + " AND ".join(cond)
    async with request.app.state.db.connection() as conn:
        rows = await conn.execute_fetchall(
            f"SELECT body FROM simulations{where} ORDER BY rowid DESC LIMIT ? OFFSET ?",
            (*args, limit, offset),
        )
        count = await conn.execute_fetchall(
            f"SELECT count(*) FROM simulations{where}", args
        )
    return {
        "schema_version": "1.0",
        "items": [json.loads(row[0]) for row in rows],
        "total": count[0][0],
        "limit": limit,
        "offset": offset,
    }


def export_markdown(body):
    plan = body.get("judge_output")
    if not plan:
        raise ApiProblem(409, "CONFLICT", "A simulação ainda não foi concluída.")
    classroom = body["classroom"]
    lines = [
        f"# Plano adaptado — {classroom['name']}",
        "",
        f"- **Turma:** {classroom['grade_level']} · {classroom['subject']}",
        f"- **Duração da aula:** {classroom['duration_minutes']} min",
        f"- **Material:** {body['lesson']['filename']} "
        f"({body['lesson']['total_pages']} páginas)",
        f"- **Contexto:** `{plan['context_fingerprint']}`",
        "",
        "## Plano consolidado",
        "",
        plan["consolidated_lesson_plan"],
        "",
        f"**Tempo total previsto:** {plan['plan_total_minutes']} min",
        "",
        "## Página a página",
        "",
    ]
    for page in plan["page_by_page_plan"]:
        lines += [
            f"### Página {page['page_index']} — risco {page['risk_level']}",
            "",
            f"**Trecho do material:** {page['original_excerpt']}",
            "",
            f"**Ação consolidada:** {page['adapted_plan_for_page']}",
            "",
        ]
        if page["blocked_students"]:
            lines += ["**Alunos em risco:** " + ", ".join(page["blocked_students"]), ""]
        for adaptation in page["micro_adaptations"]:
            resources = ", ".join(adaptation["required_resources"]) or "nenhum"
            lines += [
                f"#### {adaptation['action_title']} ({adaptation['priority']})",
                "",
                f"- **Alvo:** {', '.join(adaptation['target_pseudonyms'])}",
                f"- **Recursos:** {resources}",
                f"- **Instrução:** {adaptation['concrete_instruction']}",
                f"- **Critério de sucesso:** {adaptation['success_criterion']}",
                f"- **Plano B:** {adaptation['fallback_if_unavailable']}",
                "",
            ]
        if page["assumptions"]:
            lines += [
                "**Premissas do Juiz:**",
                *[f"- {a}" for a in page["assumptions"]],
                "",
            ]
    lines += ["## PEI vivo", ""]
    for pseudonym, updates in plan["living_pei_updates"].items():
        lines += [f"### {pseudonym}", *[f"- {u}" for u in updates], ""]
    if plan["rejected_utopian_ideas"]:
        lines += [
            "## Sugestões vetadas pelas constraints",
            "",
            *[f"- {idea}" for idea in plan["rejected_utopian_ideas"]],
            "",
        ]
    lines += [
        "## Telemetria",
        "",
        f"- **Tempo total:** {plan['telemetry']['total_latency_ms']:.0f} ms",
        f"- **Roleplay paralelo:** {plan['telemetry']['parallel_roleplay_ms']:.0f} ms",
        f"- **Custo estimado:** US$ {plan['telemetry']['estimated_cost_usd']:.4f}",
        f"- **Modo:** {plan['telemetry']['provider']}",
        "",
        "---",
        "",
        f"> {plan['disclaimer']}",
        "",
    ]
    markdown = "\n".join(lines)
    ensure_safe(markdown)
    return markdown


@router.get("/{sid}/export.md")
async def export_md(request: Request, sid: str):
    async with request.app.state.db.connection() as conn:
        body = await require(conn, "simulations", sid)
    markdown = export_markdown(body)
    return Response(
        markdown,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{sid}.md"'},
    )


@router.get("/{sid}/export.json")
async def export_json(request: Request, sid: str):
    async with request.app.state.db.connection() as conn:
        body = await require(conn, "simulations", sid)
    payload = json.dumps(body, ensure_ascii=False, indent=2)
    ensure_safe(payload)
    return Response(
        payload,
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{sid}.json"'},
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


@router.delete("/{sid}")
async def delete(request: Request, sid: str):
    state = request.app.state
    async with state.db.connection() as conn:
        await require(conn, "simulations", sid)
    task = state.jobs.running.get(sid)
    if task:
        await state.jobs.update(sid, "CANCELLED", 100, "Simulação removida.")
        task.cancel()
    async with state.db.connection() as conn:
        await conn.execute(
            "UPDATE simulations SET deleted_at=? WHERE id=?", (now(), sid)
        )
    return {"schema_version": "1.0", "deleted": True}
