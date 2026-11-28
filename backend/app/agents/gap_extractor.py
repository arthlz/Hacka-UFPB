import re

from app.schemas.student import ErrorPattern, EvidenceRef, TechnicalGapMap


# O mock reconhece a resposta da fixture acompanhada de uma marca de correção
# completa. Uma palavra de uma pergunta ("Correto ou incorreto?") não é nota.
POSITIVE_MARK = r"(?:corret[oa]|[✓✔])"
GRADE_LABEL = re.compile(r"\bcorreção(?:\s+da\s+resposta)?\s*:", re.I)
ANSWER_LABEL = re.compile(r"\bresposta\s*:\s*", re.I)
PAGE_FOOTER = re.compile(
    r"(?:^|\n)[ \t]*(?:(?:página|pág\.)\s*\d+(?:\s*(?:de|/)\s*\d+)?|\d+\s*/\s*\d+)[ \t]*\Z",
    re.I,
)
GRADED_LINEAR_ANSWER = re.compile(
    r"\bx\s*=\s*5\b\s*[.,:;!–—-]?\s*"
    r"(?:correção:\s*)?"
    rf"(?:\(\s*{POSITIVE_MARK}\s*\)|{POSITIVE_MARK})"
    r"(?:\s*,\s*\d+(?:[.,]\d+)?\s+pontos?)?(?:[.!](?=\s|$)|$)",
    re.I,
)


def has_correct_linear_answer(text):
    # Uma quebra de linha do PDF pode estar no meio do enunciado.
    text = " ".join(PAGE_FOOTER.sub("", text.rstrip()).split())
    text = GRADE_LABEL.sub("correção:", text)
    answer = ANSWER_LABEL.search(text)
    if answer:
        return GRADED_LINEAR_ANSWER.match(text, answer.end()) is not None
    return GRADED_LINEAR_ANSWER.search(text) is not None


def gaps(payload):
    mastered, patterns = [], []
    for page, text in enumerate(payload["exam_pages"], 1):
        for match in re.finditer(
            r"\b(Q[1-4])\b\s*[:.)-]?\s*(.*?)(?=\bQ[1-4]\b|\Z)", text, re.S | re.I
        ):
            question = match[1].upper()
            if question in ("Q1", "Q2"):
                if has_correct_linear_answer(match[2]):
                    mastered.append(f"Equação linear direta ({question})")
                continue
            excerpt = " ".join(match[2].split())
            if question == "Q3":
                indicator = re.search("em branco|não entendi", excerpt, re.I)
                topic, barrier = "Leitura de enunciados longos", "TEXT_COMPREHENSION"
            else:  # Q4
                indicator = re.search(r"somou\s+2\s*\+\s*3", excerpt, re.I)
                topic, barrier = "Operações com frações", "PREREQUISITE_GAP"
            if indicator is None:
                continue

            # Uma janela em torno da correção preserva a justificativa em questões longas.
            start = max(0, min(indicator.start() - 40, len(excerpt) - 160))
            evidence = EvidenceRef(
                source="exam", page_index=page, question_id=question,
                excerpt=excerpt[start:start + 160],
            )
            patterns.append(
                ErrorPattern(topic=topic, barrier_type=barrier, severity="HIGH",
                             confidence=0.8, evidence=[evidence])
            )
    return TechnicalGapMap(
        mastered_skills=mastered,
        error_patterns=patterns,
        source_exam_id=payload["exam_id"],
        recommended_scaffolding=[
            "Separar o enunciado em passos.",
            "Resolver um exemplo guiado.",
        ],
        extraction_notes=[]
        if patterns
        else ["Sem evidência suficiente nas questões reconhecidas pelo mock."],
    )
