import re

from app.schemas.student import ErrorPattern, EvidenceRef, TechnicalGapMap


def has_correct_linear_answer(excerpt):
    answer = re.split(r"\bresposta\s*:", excerpt, flags=re.I)[-1]
    value = re.search(r"\bx\s*=\s*5\b(?![.,]\d)", answer, re.I)
    if value is None:
        return False
    annotation = answer[value.end():].lstrip(" .,:;!–—-")
    return bool(re.match(r"(?:correção\s*:\s*)?(?:corret[oa]\b|[✓✔])", annotation, re.I))


def gaps(payload):
    mastered, patterns = [], []
    for page, text in enumerate(payload["exam_pages"], 1):
        for match in re.finditer(
            r"\b(Q[1-4])\b\s*[:.)-]?\s*(.*?)(?=\bQ[1-4]\b|\Z)", text, re.S | re.I
        ):
            question, excerpt = match[1].upper(), " ".join(match[2].split())
            if question in ("Q1", "Q2"):
                if has_correct_linear_answer(excerpt):
                    mastered.append(f"Equação linear direta ({question})")
                continue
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
