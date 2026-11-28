"""Validação determinística sobre o plano que efetivamente chegará à sala."""

import re
import unicodedata

from app.schemas.simulation import ConstraintViolation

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
        for rule, pattern in rules.items():
            if pattern and re.search(pattern, fold(text)):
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
            check_text(
                " ".join(
                    (
                        a.action_title,
                        a.concrete_instruction,
                        a.success_criterion,
                        a.fallback_if_unavailable,
                    )
                ),
                a.id,
            )
    return violations
