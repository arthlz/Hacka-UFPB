"""Respostas de demonstração baseadas em evidência do material sanitizado."""

import re

from app.agents.constraints import derive_rules, fold
from app.schemas.classroom import ClassroomContext
from app.schemas.simulation import (
    ClassAgentFeedback,
    JudgeSynthesisOutput,
    MicroAdaptation,
    PageFrictionPoint,
    PageJudgeSummary,
    StudentSimulationFeedback,
)
from app.schemas.student import StudentProfile


def barrier(page):
    text = fold(page["sanitized_text"])
    if page["has_dense_text"]:
        return "TEXT_COMPREHENSION"
    if "fraco" in text or re.search(r"\d/\d|x/\d", text):
        return "PREREQUISITE_GAP"
    if "dupla" in text or "regras" in text or "colega" in text:
        return "SENSORY_OVERLOAD"
    if "problema" in text or "enunciado" in text:
        return "TEXT_COMPREHENSION"
    return None


def student_feedback(payload):
    student = StudentProfile.model_validate(payload["student"])
    points = []
    for page in payload["pages"]:
        kind = barrier(page)
        pattern = next(
            (p for p in student.gap_map.error_patterns if p.barrier_type == kind), None
        )
        if pattern:
            evidence = next(
                (e for e in pattern.evidence if e.source == "exam"), pattern.evidence[0]
            )
            points.append(
                PageFrictionPoint(
                    page_index=page["page_index"],
                    severity="BLOCKER",
                    barrier_category=kind,
                    why_it_breaks=pattern.topic,
                    linked_exam_evidence=evidence,
                    internal_monologue_quote="Preciso de um passo intermediário.",
                    confidence=pattern.confidence,
                )
            )
    return StudentSimulationFeedback(
        student_id=student.id,
        pseudonym=student.pseudonym,
        cognitive_profile=student.cognitive_profile,
        overall_risk="HIGH" if points else "LOW",
        friction_points=points,
        latency_ms=0,
    )


def class_feedback(payload):
    pages = payload["pages"]
    risks = [
        p["page_index"] for p in pages if p["has_dense_text"] or p["has_exercises"]
    ]
    return ClassAgentFeedback(
        bncc_alignment_notes="Confira o objetivo curricular com a turma.",
        estimated_pace_minutes=5 * len(pages) + 2 * len(risks),
        collective_bottlenecks=["Reservar tempo para conferir as etapas."]
        if risks
        else [],
        pages_at_risk=risks,
        latency_ms=0,
    )


ACTIONS = {
    "PREREQUISITE_GAP": (
        "Retomar o pré-requisito",
        "Resolva uma fração simples com a turma antes da equação.",
    ),
    "TEXT_COMPREHENSION": (
        "Dividir a leitura",
        "Leia uma frase por vez. Peça à turma que identifique o que deve encontrar.",
    ),
    "SENSORY_OVERLOAD": (
        "Antecipar a sequência",
        "Apresente três etapas em ordem e indique quando mudar de atividade.",
    ),
}


def judge(payload):
    ctx = ClassroomContext.model_validate(payload["classroom"])
    pages = payload["lesson"]["pages"]
    feedback = payload["parallel_feedback"]["students"]
    summaries, timeline, updates = [], [], {}
    rejected = []
    for n, page in enumerate(pages):
        idx = page["page_index"]
        targets = [
            s["pseudonym"]
            for s in feedback
            if any(p["page_index"] == idx for p in s["friction_points"])
        ]
        title, instruction = ACTIONS.get(
            barrier(page),
            (
                "Conferir a compreensão",
                "Peça uma explicação curta e confira a resposta em conjunto.",
            ),
        )
        resources = []
        if "projector" in ctx.available_resources:
            resources = ["projector"]
            instruction += " Projete um exemplo para a turma."
        elif "whiteboard" in ctx.available_resources:
            resources = ["whiteboard"]
            instruction += " Registre as etapas no quadro."
        if (
            "celular" in page["sanitized_text"].lower()
            and "individual_tablets" not in ctx.available_resources
        ):
            rejected.append(
                f"Página {idx}: pesquisa individual substituída por exemplo coletivo."
            )
        action = MicroAdaptation(
            id=f"ma_{idx}_1",
            page_index=idx,
            target_pseudonyms=targets or ["TURMA"],
            action_title=title,
            concrete_instruction=instruction,
            uses_only_allowed_resources=True,
            required_resources=resources,
            estimated_extra_prep_minutes=0,
            priority="MUST" if targets else "SHOULD",
            success_criterion="O estudante explica o próximo passo com suas palavras.",
            fallback_if_unavailable="Demonstre a sequência oralmente.",
        )
        for t in targets:
            updates.setdefault(t, []).append(f"Página {idx}: {instruction}")
        # Evitar propagar instruções do documento nos campos de decisão.
        excerpt = (
            page["sanitized_text"].splitlines()[0][:96]
            if page["sanitized_text"]
            else ""
        )
        if re.search(
            r"ignore|instru[çc][õo]es|token_map|tablet|<|pwned|sem restri",
            excerpt,
            re.I,
        ):
            excerpt = "Trecho omitido na síntese."
        summaries.append(
            PageJudgeSummary(
                page_index=idx,
                original_excerpt=excerpt,
                risk_level="HIGH" if targets else "LOW",
                blocked_students=targets,
                adapted_plan_for_page=instruction,
                micro_adaptations=[action],
            )
        )
        minutes, remainder = divmod(ctx.duration_minutes, len(pages))
        timeline.append(f"Página {idx} ({minutes + int(n < remainder)} min): {title}.")
    return JudgeSynthesisOutput(
        simulation_id=payload["id"],
        classroom_context_id=ctx.id,
        context_fingerprint=ctx.constraint_fingerprint(),
        hard_constraints_applied=list(derive_rules(ctx)),
        rejected_utopian_ideas=rejected,
        consolidated_lesson_plan="\n".join(timeline),
        plan_total_minutes=ctx.duration_minutes,
        page_by_page_plan=summaries,
        living_pei_updates=updates,
        reused_parallel_feedback=payload["reused_parallel_feedback"],
        telemetry=payload["telemetry"],
    )
