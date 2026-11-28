from typing import Literal

from pydantic import Field, model_validator

from .base import BaseModel

BarrierType = Literal[
    "PREREQUISITE_GAP",
    "TEXT_COMPREHENSION",
    "WORKING_MEMORY",
    "SENSORY_OVERLOAD",
    "ATTENTION_REGULATION",
]
Severity = Literal["HIGH", "MEDIUM", "LOW"]


class EvidenceRef(BaseModel):
    source: Literal["exam", "teacher_observation", "lesson"]
    question_id: str | None = None  # "Q3"
    page_index: int | None = None  # 1-based
    excerpt: str  # trecho JÁ sanitizado, curto
    note: str = ""


class ErrorPattern(BaseModel):
    topic: str
    barrier_type: BarrierType
    severity: Severity
    evidence: list[EvidenceRef] = Field(min_length=1)
    confidence: float = Field(ge=0.0, le=1.0)


class TechnicalGapMap(BaseModel):
    schema_version: str = "1.0"
    mastered_skills: list[str]
    error_patterns: list[ErrorPattern]
    recommended_scaffolding: list[str] = Field(min_length=2, max_length=4)
    source_exam_id: str | None = None
    extraction_notes: list[str] = []  # limitações, dúvidas, baixa legibilidade

    @model_validator(mode="after")
    def explain_low_confidence(self):
        if (
            any(p.confidence < 0.6 for p in self.error_patterns)
            and not self.extraction_notes
        ):
            raise ValueError("Explique a limitação na extração.")
        return self


class StudentProfile(BaseModel):
    schema_version: str = "1.0"
    id: str
    classroom_id: str | None = None  # None = preset compartilhado entre salas
    pseudonym: str  # "[ALUNO_A]"
    display_label: str  # "Aluno A — TEA Nível 1"
    cognitive_profile: str  # "TEA Nível 1", "Dislexia", "Defasagem"
    teacher_observations: str  # já sanitizada
    sensory_triggers: list[str] = []
    gap_map: TechnicalGapMap
    data_origin: Literal["preset", "teacher_input"] = "preset"
    is_preset: bool = True
    created_at: str
