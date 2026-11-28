import re

from app.schemas.student import ErrorPattern, EvidenceRef, TechnicalGapMap


# O mock reconhece a resposta da fixture acompanhada de uma marca de correção
# completa. Uma palavra de uma pergunta ("Correto ou incorreto?") não é nota.
POSITIVE_MARK = r"(?:corret[oa]|[✓✔])"
GRADE_LABEL = re.compile(r"\bcorreção(?:\s+da\s+resposta)?\s*:", re.I)
ANSWER_LABEL = re.compile(r"\bresposta\s*:\s*", re.I)
ANSWER_KEY_FIELD = re.compile(
    r"\b(?:gabarito|resposta esperada|(?:solução|resolução|resposta) d[oa] professor[a]?)\s*:",
    re.I,
)
SCORE_FIELD = re.compile(
    r"\b(?:nota|pontuação)[ \t]*:[ \t]*"
    r"(?:\d+(?:[.,]\d+)?(?:[ \t]*(?:/|de)[ \t]*\d+(?:[.,]\d+)?)?"
    r"(?:[ \t]+pontos?)?|[^\r\n;|]*)",
    re.I,
)
QUESTION_LABEL = re.compile(r"\b(Q[1-4])\b\s*[:.)-]?\s*", re.I)
TRAILING_KEY_LABEL = re.compile(
    r"(?:\bgabarito[ \t]*:|^[ \t]*gabarito\b)\s*\Z", re.I | re.M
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
    # Localize a resposta antes de interpretar o valor (possivelmente textual) da nota.
    student_work = GRADE_LABEL.sub("correção:", text).strip()
    answer = ANSWER_LABEL.search(student_work)
    if answer:
        student_work = student_work[answer.end():]
    leading_score = SCORE_FIELD.match(student_work)
    if leading_score:
        student_work = student_work[leading_score.end():]
    # Uma nota após a tentativa encerra o trecho atribuído ao aluno.
    student_work = SCORE_FIELD.split(student_work, maxsplit=1)[0]
    for field in student_work.split("|"):
        # Uma quebra de linha do PDF pode estar no meio do enunciado.
        normalized = " ".join(PAGE_FOOTER.sub("", field.rstrip()).split())
        if GRADED_LINEAR_ANSWER.search(normalized):
            return True
    return False


def student_questions(pages):
    seen = set()
    follows_key_label = False
    for page, text in enumerate(pages, 1):
        parts = QUESTION_LABEL.split(text)
        # Só a próxima questão consome o rótulo, mesmo após cabeçalhos de página.
        if TRAILING_KEY_LABEL.search(parts[0]):
            follows_key_label = True
        for index in range(1, len(parts), 2):
            question, body = parts[index].upper(), parts[index + 1]
            if follows_key_label and (not seen or question in seen):
                return
            seen.add(question)
            yield page, question, ANSWER_KEY_FIELD.split(body, maxsplit=1)[0]
            follows_key_label = bool(TRAILING_KEY_LABEL.search(body))


def gaps(payload):
    mastered, patterns = [], []
    for page, question, student_work in student_questions(payload["exam_pages"]):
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
