import re

from app.schemas.student import ErrorPattern, EvidenceRef, TechnicalGapMap


# O mock reconhece a resposta da fixture acompanhada de uma marca de correção
# completa. Uma palavra de uma pergunta ("Correto ou incorreto?") não é nota.
POSITIVE_MARK = r"(?:corret[oa]|[✓✔])"
GRADED_LINEAR_ANSWER = re.compile(
    r"\bx\s*=\s*5\b\s*[.,:;!–—-]?\s*"
    r"(?:correção(?:\s+da\s+resposta)?\s*:\s*)?"
    rf"(?:\(\s*{POSITIVE_MARK}\s*\)|{POSITIVE_MARK})"
    r"(?:\s*,\s*\d+(?:[.,]\d+)?\s+pontos?)?[.!]?\s*\Z",
    re.I,
)


def gaps(payload):
    mastered, patterns = [], []
    for page, text in enumerate(payload["exam_pages"], 1):
        for match in re.finditer(
            r"\b(Q[1-4])\b\s*[:.)-]?\s*(.*?)(?=\bQ[1-4]\b|\Z)", text, re.S | re.I
        ):
            question, excerpt = match[1].upper(), " ".join(match[2].split())
            if question in ("Q1", "Q2"):
                if GRADED_LINEAR_ANSWER.search(excerpt):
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
