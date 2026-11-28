"""Agente mock do pós-aula: propõe atualizações do PEI a partir do que o professor registrou."""

import re

from app.schemas.post_lesson import (
    PeiSuggestionDraft,
    PostLessonSynthesis,
    SuggestionBasis,
)

TOKEN = re.compile(r"\[ALUNO_([A-Z]+)\]")
# Só a letra maiúscula conta: "a aluna a quem pedi" não cita ninguém.
SPOKEN = re.compile(r"\b(?:[Aa]lun[oa]|[Ee]studante)[ \t]+([A-Z]{1,2})\b(?![a-zà-ÿ])")
SENTENCE = re.compile(r"[^.!?\n]+[.!?]?")
ADAPTATION = {
    "YES": "funcionou na página {page}. Manter no PEI",
    "PARTIALLY": "ajudou em parte na página {page}. Ajustar antes de repetir",
    "NO": "não funcionou na página {page}. Rever o apoio antes de repetir",
}


def mentioned(text):
    """Pseudônimos citados no relato, pelo token ou pela forma falada (aluno A)."""
    letters = TOKEN.findall(text) + SPOKEN.findall(text)
    return list(dict.fromkeys(f"[ALUNO_{letter}]" for letter in letters))


def participation(entry):
    """Texto e autonomia observada. A ausência de evidência fica 'a verificar'."""
    done, support = entry.get("completed_activity"), entry.get("needed_support")
    if not entry.get("attended", True):
        return "Faltou a esta aula. Retomar a atividade antes de avançar.", "TO_VERIFY"
    if done == "YES" and support:
        text = "Concluiu a atividade com apoio. Manter o apoio e observar se pode ser reduzido."
        return text, "WITH_SUPPORT"
    if done == "YES" and support is False:
        return "Concluiu a atividade sem apoio extra nesta aula.", "AUTONOMOUS"
    if done == "YES":
        return (
            "Concluiu a atividade. Falta registrar se precisou de apoio.",
            "TO_VERIFY",
        )
    if done == "PARTIALLY":
        text = (
            "Concluiu parte da atividade. Retomar o trecho que faltou antes de avançar."
        )
        return text, "WITH_SUPPORT" if support else "TO_VERIFY"
    if done == "NO":
        text = "Não concluiu a atividade. Conferir em que passo parou antes da próxima aula."
        return text, "TO_VERIFY"
    if entry.get("participated") == "NO":
        text = (
            "Não participou da atividade. Conversar com o estudante sobre a barreira."
        )
        return text, "TO_VERIFY"
    return None


def suggest(payload):
    students = {s["pseudonym"]: s["id"] for s in payload["students"]}
    plan, record, drafts = payload["adaptations"], payload["record"], []
    for entry in record["participation"]:
        result = participation(entry)
        if result:
            drafts.append(
                PeiSuggestionDraft(
                    student_id=entry["student_id"],
                    text=result[0],
                    autonomy=result[1],
                    basis=[SuggestionBasis(kind="PARTICIPATION")],
                )
            )
    for outcome in record["adaptations"]:
        adaptation = plan[outcome["adaptation_id"]]
        title, page = adaptation["action_title"], adaptation["page_index"]
        if not outcome["applied"]:
            text = f"«{title}» não foi aplicada. Segue como sugestão a experimentar."
        elif outcome.get("worked"):
            text = f"«{title}» {ADAPTATION[outcome['worked']].format(page=page)}."
        else:
            continue
        # Adaptação da turma inteira não vira item de PEI individual.
        for pseudonym in adaptation["target_pseudonyms"]:
            if pseudonym in students:
                basis = SuggestionBasis(
                    kind="ADAPTATION", adaptation_id=outcome["adaptation_id"]
                )
                drafts.append(
                    PeiSuggestionDraft(
                        student_id=students[pseudonym], text=text, basis=[basis]
                    )
                )
    account = record.get("account") or ""
    for pseudonym in mentioned(account):
        if pseudonym not in students:
            continue
        # O relato só aparece como trecho citado; o texto da sugestão não o reescreve.
        excerpts = [
            " ".join(sentence.split())[:240]
            for sentence in SENTENCE.findall(account)
            if pseudonym in mentioned(sentence)
        ]
        drafts.append(
            PeiSuggestionDraft(
                student_id=students[pseudonym],
                text=f"O relato cita {pseudonym}. Confira o trecho e registre o que foi observado.",
                basis=[
                    SuggestionBasis(kind="ACCOUNT", excerpt=e) for e in excerpts[:2]
                ],
            )
        )
    return PostLessonSynthesis(suggestions=drafts)
