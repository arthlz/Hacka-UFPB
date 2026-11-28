import asyncio
import json
from time import perf_counter

from app.agents import mock_agents
from app.agents.constraints import enforce, validate_output
from app.common import ApiProblem
from app.observability.metrics import metrics
from app.privacy_gate.anonymizer import ensure_safe
from app.schemas.classroom import ClassroomContext
from app.schemas.simulation import (
    ClassAgentFeedback,
    JudgeSynthesisOutput,
    SimulationTelemetry,
    StudentSimulationFeedback,
)


def elapsed(start):
    return (perf_counter() - start) * 1000


async def roleplay(state, body):
    pages = body["lesson"]["pages"]
    agents = [
        (
            "class",
            ClassAgentFeedback,
            {"classroom": body["classroom"], "pages": pages},
            mock_agents.class_feedback,
        )
    ]
    agents.extend(
        (
            "student:" + s["id"],
            StudentSimulationFeedback,
            {"student": s, "pages": pages, "classroom": body["classroom"]},
            mock_agents.student_feedback,
        )
        for s in body["students"]
    )

    gate = asyncio.Semaphore(state.settings.max_concurrent_agents)

    async def run(name, schema, payload, factory):
        try:
            async with gate:
                result = await state.provider.generate(schema, payload, factory)
            return name, result.model_dump(mode="json")
        except Exception:
            return name, None

    def summary(name, result):
        if name != "class":
            return result["overall_risk"], f"Gêmeo digital {result['pseudonym']} leu a aula."
        late = result["estimated_pace_minutes"] > body["classroom"]["duration_minutes"]
        risk = "HIGH" if late else "MEDIUM" if result["pages_at_risk"] else "LOW"
        return risk, "Agente Turma estimou o ritmo da aula."

    feedback, failed = {"class": None, "students": []}, []
    tasks = [asyncio.create_task(run(*agent)) for agent in agents]
    try:
        for i, task in enumerate(asyncio.as_completed(tasks), 1):
            name, result = await task
            if result is None:
                failed.append(name)
                metrics.inc("llm_fallback_total", {"agent": name.split(":")[0]})
                continue
            if name == "class":
                feedback["class"] = result
            else:
                feedback["students"].append(result)
            risk, message = summary(name, result)
            await state.jobs.update(
                body["id"],
                "SIMULATING_PARALLEL",
                30 + 35 * i // len(tasks),
                message,
                kind="AGENT_COMPLETED",
                agent=name,
                payload={"latency_ms": result["latency_ms"], "risk": risk},
            )
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
    if len(failed) == len(agents):
        raise ApiProblem(503, "LLM_UNAVAILABLE", "Nenhum agente concluiu a análise.")
    feedback["students"].sort(key=lambda s: s["student_id"])
    return feedback, failed


async def pipeline(state, body):
    sid = body["id"]
    begin = perf_counter()
    await state.jobs.update(
        sid, "ANONYMIZING", 10, "Conferindo os dados pseudonimizados."
    )
    tick = perf_counter()
    ensure_safe(json.dumps(body, ensure_ascii=False))
    privacy_ms = elapsed(tick)
    await state.jobs.update(
        sid, "SIMULATING_PARALLEL", 30, "Analisando a aula e os perfis."
    )
    tick = perf_counter()
    if body["reused_parallel_feedback"]:
        feedback, failed = body["parallel_feedback"], body["failed_agents"]
    else:
        feedback, failed = await roleplay(state, body)
    parallel_ms = elapsed(tick)
    await state.jobs.update(
        sid, "JUDGING_CONSTRAINTS", 70, "Validando adaptações para os recursos da sala."
    )
    tick = perf_counter()
    calls = 0 if body["reused_parallel_feedback"] else len(body["students"]) + 1
    telemetry = SimulationTelemetry(
        total_latency_ms=0,
        anonymization_ms=privacy_ms,
        parallel_roleplay_ms=parallel_ms,
        judge_ms=0,
        total_input_tokens=0,
        total_output_tokens=0,
        by_tier={"fast_text": {"calls": calls}, "reasoning_pro": {"calls": 1}},
        estimated_cost_usd=0,
        estimated_cost_brl=0,
        usd_to_brl=state.settings.llm_usd_to_brl,
    )
    payload = body | {
        "parallel_feedback": feedback,
        "telemetry": telemetry.model_dump(),
    }
    output = await state.provider.generate(
        JudgeSynthesisOutput, payload, mock_agents.judge
    )
    ctx = ClassroomContext.model_validate(body["classroom"])
    pages = {p["page_index"] for p in body["lesson"]["pages"]}
    targets = {s["pseudonym"] for s in body["students"]}
    violations = validate_output(output, ctx, pages, targets)
    for violation in violations:
        metrics.inc(
            "constraint_violations_total", {"rule_id": violation.rule_id}
        )
    if violations:
        # Uma rodada de reparo por reconstrução determinística e revalidação integral.
        output = mock_agents.judge(payload)
        output.constraint_violations = [
            v.model_copy(update={"action": "repaired"}) for v in violations
        ]
        output.rejected_utopian_ideas.extend(
            dict.fromkeys(
                f"{v.rule_id}: sugestão do Juiz reescrita antes da publicação."
                for v in violations
            )
        )
        if validate_output(output, ctx, pages, targets):
            # O que o reparo não resolveu sai do plano. Nada é publicado com violação aberta.
            output, removed = enforce(output, ctx, pages, targets)
            output.constraint_violations.extend(removed)
        if validate_output(output, ctx, pages, targets):
            raise ApiProblem(
                422, "CONSTRAINT_REPAIR_FAILED", "Não foi possível validar o plano."
            )
    telemetry.judge_ms, telemetry.total_latency_ms = elapsed(tick), elapsed(begin)
    output.telemetry = telemetry
    ensure_safe(output.model_dump_json())
    await state.jobs.update(
        sid,
        "COMPLETED",
        100,
        "Plano disponível.",
        kind="COMPLETED",
        patch={
            "parallel_feedback": feedback,
            "failed_agents": failed,
            "judge_output": output.model_dump(),
            "telemetry": telemetry.model_dump(),
        },
    )


async def execute(state, body):
    try:
        async with asyncio.timeout(90):
            await pipeline(state, body)
    except TimeoutError:
        # Spec 00: timeout global encerra em CANCELLED, como a ação do usuário.
        await state.jobs.update(
            body["id"],
            "CANCELLED",
            100,
            "A simulação passou do tempo limite. Tente de novo ou use o modo demonstração.",
            payload={"code": "LLM_TIMEOUT", "retryable": True},
        )
    except asyncio.CancelledError:
        await state.jobs.update(body["id"], "CANCELLED", 100, "Simulação cancelada.")
    except Exception as exc:
        code = exc.code if isinstance(exc, ApiProblem) else "INTERNAL_ERROR"
        message = (
            exc.message
            if isinstance(exc, ApiProblem)
            else "A análise falhou. Tente novamente."
        )
        # Falha do Privacy Gate pede correção do material, não nova tentativa.
        retryable = code != "PRIVACY_GATE_FAILED"
        await state.jobs.update(
            body["id"],
            "FAILED",
            100,
            message,
            kind="FAILED",
            patch={"error": {"code": code, "message": message, "retryable": retryable}},
            payload={"code": code, "retryable": retryable},
        )
