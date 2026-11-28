import re

from app.schemas.student import ErrorPattern, EvidenceRef, TechnicalGapMap


# O mock reconhece a resposta da fixture acompanhada de uma marca de correção
# completa. Uma palavra de uma pergunta ("Correto ou incorreto?") não é nota.
POSITIVE_MARK = r"(?:corret[oa]|[✓✔])"
GRADE_LABEL = re.compile(r"\bcorreção(?:\s+da\s+resposta)?\s*:", re.I)
ANSWER_LABEL = re.compile(r"\bresposta\s*:\s*", re.I)
ANSWER_KEY_FIELD = re.compile(r"\b(?:gabarito|resposta esperada)\s*:", re.I)
SCORE_FIELD = re.compile(r"\b(?:nota|pontuação)\s*:", re.I)
ANSWER_KEY_SECTION = re.compile(
    r"(?:\bgabarito[ \t]*:|^[ \t]*gabarito\b)\s*(?=Q[1-4]\b|\Z)", re.I | re.M
)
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
    student_work = GRADE_LABEL.sub("correção:", text)
    answer = ANSWER_LABEL.search(student_work)
    if answer:
        student_work = student_work[answer.end():]
    # A nota é um campo separado. Preserve o visto que encerra a resposta.
    student_work = SCORE_FIELD.split(student_work, maxsplit=1)[0]
    # Uma quebra de linha do PDF pode estar no meio do enunciado.
    normalized = " ".join(PAGE_FOOTER.sub("", student_work.rstrip()).split())
    return GRADED_LINEAR_ANSWER.search(normalized) is not None


def gaps(payload):
    mastered, patterns = [], []
    for page, text in enumerate(payload["exam_pages"], 1):
        # Um gabarito em seção própria pode repetir todos os números de questão.
        key_section = ANSWER_KEY_SECTION.search(text)
        if key_section:
            text = text[:key_section.start()]
        for match in re.finditer(
            r"\b(Q[1-4])\b\s*[:.)-]?\s*(.*?)(?=\bQ[1-4]\b|\Z)", text, re.S | re.I
        ):
            question = match[1].upper()
            # O gabarito é uma fonte do professor, mesmo que contenha "Resposta:".
            student_work = ANSWER_KEY_FIELD.split(match[2], maxsplit=1)[0]
            if question in ("Q1", "Q2"):
                if has_correct_linear_answer(student_work):
                    mastered.append(f"Equação linear direta ({question})")
                continue
            excerpt = " ".join(student_work.split())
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
        if key_section:
            break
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
