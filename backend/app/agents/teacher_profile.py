"""Perfil escrito pelo professor: o que o aluno já faz, onde trava e o que ajuda."""

from app.agents.constraints import fold
from app.schemas.student import ErrorPattern, EvidenceRef, TechnicalGapMap

# A primeira família que casar define a barreira. Sem pista, é lacuna de pré-requisito.
CUES = (
    ("SENSORY_OVERLOAD", ("barulho", "ruido", "som alto", "luz", "claridade", "cheiro", "sensorial", "aglomera")),
    ("ATTENTION_REGULATION", ("atencao", "foco", "distrai", "concentra", "inquiet", "agita", "impuls")),
    ("TEXT_COMPREHENSION", ("enunciado", "texto", "leitura", "ler", "interpreta", "letra", "palavra", "copia")),
    ("WORKING_MEMORY", ("memoria", "passo", "etapa", "sequencia", "esquece", "instruc")),
)
DEFAULT_SUPPORTS = ("Separar o enunciado em passos.", "Resolver um exemplo guiado.")
NO_EXAM = "Sem evidência suficiente nas questões reconhecidas pelo mock."


def barrier_of(text):
    words = fold(text)
    return next(
        (kind for kind, cues in CUES if any(cue in words for cue in cues)),
        "PREREQUISITE_GAP",
    )


def from_teacher(pattern):
    return all(e.source == "teacher_observation" for e in pattern.evidence)


def teacher_barriers(gap_map):
    return [p.topic for p in gap_map.error_patterns if from_teacher(p)]


def merged(gap_map, *, mastered=None, barriers=None, supports=None):
    """Aplica as listas do professor. `None` mantém o que o perfil já tinha."""
    patterns = gap_map.error_patterns
    if barriers is not None:
        # O que veio de prova continua; só o que o professor escreveu é trocado.
        patterns = [p for p in patterns if not from_teacher(p)] + [
            ErrorPattern(
                topic=text,
                barrier_type=barrier_of(text),
                severity="MEDIUM",
                confidence=0.7,
                evidence=[EvidenceRef(source="teacher_observation", excerpt=text[:160])],
            )
            for text in barriers
        ]
    notes = [n for n in gap_map.extraction_notes if n != NO_EXAM or not patterns]
    if supports is not None:
        supports = supports[:4]
        missing = [s for s in DEFAULT_SUPPORTS if s not in supports][: max(0, 2 - len(supports))]
        if missing and "Apoios completados com sugestões gerais." not in notes:
            notes.append("Apoios completados com sugestões gerais.")
        supports = supports + missing
    if any(from_teacher(p) for p in patterns) and "Barreiras informadas pelo professor." not in notes:
        notes.append("Barreiras informadas pelo professor.")
    return TechnicalGapMap(
        mastered_skills=gap_map.mastered_skills if mastered is None else mastered,
        error_patterns=patterns,
        recommended_scaffolding=supports or gap_map.recommended_scaffolding,
        source_exam_id=gap_map.source_exam_id,
        extraction_notes=notes,
    )
