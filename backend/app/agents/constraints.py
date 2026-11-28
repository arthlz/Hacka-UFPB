"""Validação determinística sobre o plano que efetivamente chegará à sala."""

import re
import unicodedata

from app.schemas.simulation import ConstraintViolation, PageJudgeSummary

# Condições de ativação por recurso ausente, com radicais flexionáveis em português.
RESOURCE_RULES = {
    "internet": (
        "NO_INTERNET_APPS",
        r"\b(internet|apps?|aplicativos?|kahoot|quiz online|youtube|qr[ -]?code|plataformas?|formularios? online)\b",
    ),
    "projector": (
        "NO_PROJECTOR_VISUAL",
        r"\b(projetor\w*|projete|projetar|datashow|slides? animad\w*|video projetado)\b",
    ),
    "individual_tablets": (
        "NO_INDIVIDUAL_DEVICES",
        r"\b(tablets?|celular(?:es)?|leitor(?:es)? digita\w*|audio individual)\b",
    ),
    "printed_handouts": ("NO_PRINT_WITHOUT_HANDOUTS", r"\b(imprim\w*|impress[ao]s?)\b"),
    "audio_system": (
        "NO_AUDIO_WITHOUT_SYSTEM",
        r"\b(caixa[s]? de som|audio em sala|sistema de som)\b",
    ),
    "whiteboard": ("NO_WHITEBOARD", r"\b(quadro|lousa)\b"),
}


def fold(value):
    return "".join(
        c
        for c in unicodedata.normalize("NFD", value.lower())
        if not unicodedata.combining(c)
    )


def derive_rules(ctx):
    rules = dict(
        rule
        for resource, rule in RESOURCE_RULES.items()
        if resource not in ctx.available_resources
    )
    rules.update(
        NO_SPECIALIST_REQUIRED=r"\b(aee|fonoaudiolog\w*)\b",
        NO_NEW_MEDICAL_DIAGNOSIS=r"\b(diagnosticar|confirmar (?:tea|tdah)|laudo)\b",
        TIME_BUDGET=None,
    )
    if ctx.noise_level == "high":
        rules["QUIET_ROOM_REQUIRED"] = (
            r"\b(local silencioso|sala silenciosa|sala de apoio)\b"
        )
    if ctx.student_count >= 25 and not ctx.teaching_assistant_present:
        rules["NO_LONG_1ON1"] = (
            r"(?:individual|1-a-1|um a um).{0,36}(?:prolongad\w*|(?:[3-9]|\d{2,})\s*min)"
        )
    return rules


def broken_rules(text, rules):
    """Regras cujo padrão proibido aparece no texto."""
    flat = fold(text)
    return [
        rule for rule, pattern in rules.items() if pattern and re.search(pattern, flat)
    ]


def adaptation_text(adaptation):
    return " ".join(
        (
            adaptation.action_title,
            adaptation.concrete_instruction,
            adaptation.success_criterion,
            adaptation.fallback_if_unavailable,
        )
    )


def validate_output(plan, ctx, pages, pseudonyms):
    violations = []
    rules = derive_rules(ctx)

    def reject(rule, item=None):
        violations.append(
            ConstraintViolation(
                rule_id=rule,
                adaptation_id=item,
                detail="Incompatível com esta sala ou material.",
                action="rejected",
            )
        )

    def check_text(text, item=None):
        for rule in broken_rules(text, rules):
            reject(rule, item)

    allowed = set(ctx.available_resources)
    if not 0 < plan.plan_total_minutes <= ctx.duration_minutes:
        reject("TIME_BUDGET")
    if {p.page_index for p in plan.page_by_page_plan} != pages or len(
        plan.page_by_page_plan
    ) != len(pages):
        reject("PAGE_COVERAGE")
    check_text(plan.consolidated_lesson_plan)
    for target, updates in plan.living_pei_updates.items():
        if target not in pseudonyms:
            reject("UNKNOWN_TARGET")
        for text in updates:
            check_text(text)
    for p in plan.page_by_page_plan:
        check_text(p.adapted_plan_for_page)
        if set(p.blocked_students) - pseudonyms:
            reject("UNKNOWN_TARGET")
        for a in p.micro_adaptations:
            if a.page_index != p.page_index or a.page_index not in pages:
                reject("UNKNOWN_PAGE", a.id)
            if not a.target_pseudonyms or set(a.target_pseudonyms) - pseudonyms - {
                "TURMA"
            }:
                reject("UNKNOWN_TARGET", a.id)
            if not a.uses_only_allowed_resources or set(a.required_resources) - allowed:
                reject("UNAVAILABLE_RESOURCE", a.id)
            check_text(adaptation_text(a), a.id)
    return violations


SAFE_PAGE_PLAN = (
    "Siga o material desta página e confira a compreensão oralmente antes de avançar."
)


def enforce(plan, ctx, pages, pseudonyms):
    """Último recurso após o reparo: remove o que ainda viola e relata cada remoção."""
    plan = plan.model_copy(deep=True)
    rules = derive_rules(ctx)
    allowed = set(ctx.available_resources)
    removed = []

    def drop(rule, detail, item=None):
        removed.append(
            ConstraintViolation(
                rule_id=rule, adaptation_id=item, detail=detail, action="rejected"
            )
        )

    summaries = {}
    for page in plan.page_by_page_plan:
        if page.page_index not in pages or page.page_index in summaries:
            drop("PAGE_COVERAGE", f"Página {page.page_index} fora do material.")
            continue
        kept = []
        for a in page.micro_adaptations:
            broken = broken_rules(adaptation_text(a), rules)
            if a.page_index != page.page_index:
                broken.append("UNKNOWN_PAGE")
            if not a.target_pseudonyms or set(a.target_pseudonyms) - pseudonyms - {
                "TURMA"
            }:
                broken.append("UNKNOWN_TARGET")
            if not a.uses_only_allowed_resources or set(a.required_resources) - allowed:
                broken.append("UNAVAILABLE_RESOURCE")
            if not broken:
                kept.append(a)
            for rule in dict.fromkeys(broken):
                drop(rule, f"Adaptação da página {page.page_index} removida.", a.id)
        page.micro_adaptations = kept
        if set(page.blocked_students) - pseudonyms:
            drop("UNKNOWN_TARGET", f"Alunos da página {page.page_index} corrigidos.")
            page.blocked_students = [s for s in page.blocked_students if s in pseudonyms]
        broken = broken_rules(page.adapted_plan_for_page, rules)
        if broken:
            page.adapted_plan_for_page = SAFE_PAGE_PLAN
            for rule in broken:
                drop(rule, f"Resumo da página {page.page_index} substituído.")
        summaries[page.page_index] = page
    for index in sorted(pages - set(summaries)):
        drop("PAGE_COVERAGE", f"Página {index} recebeu o plano padrão.")
        summaries[index] = PageJudgeSummary(
            page_index=index,
            original_excerpt="",
            risk_level="LOW",
            blocked_students=[],
            adapted_plan_for_page=SAFE_PAGE_PLAN,
            micro_adaptations=[],
            assumptions=["Página sem avaliação do Juiz; plano padrão aplicado."],
        )
    plan.page_by_page_plan = [summaries[index] for index in sorted(summaries)]

    updates = {}
    for target, lines in plan.living_pei_updates.items():
        if target not in pseudonyms:
            drop("UNKNOWN_TARGET", "Registro de PEI sem aluno correspondente.")
            continue
        updates[target] = []
        for line in lines:
            broken = broken_rules(line, rules)
            if not broken:
                updates[target].append(line)
            for rule in broken:
                drop(rule, "Registro de PEI removido.")
    plan.living_pei_updates = updates

    broken = broken_rules(plan.consolidated_lesson_plan, rules)
    if broken:
        plan.consolidated_lesson_plan = "\n".join(
            f"Página {index}: {summaries[index].adapted_plan_for_page}"
            for index in sorted(summaries)
        )
        for rule in broken:
            drop(rule, "Plano consolidado reescrito a partir das páginas válidas.")
    if not 0 < plan.plan_total_minutes <= ctx.duration_minutes:
        plan.plan_total_minutes = ctx.duration_minutes
        drop("TIME_BUDGET", "Tempo total ajustado à duração da aula.")
    plan.rejected_utopian_ideas = [
        *plan.rejected_utopian_ideas,
        *dict.fromkeys(f"{v.rule_id}: {v.detail}" for v in removed),
    ]
    return plan, removed
