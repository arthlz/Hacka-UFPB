"""Contratos do registro pós-aula: relato, o que foi aplicado e sugestões para o PEI."""

from typing import Literal

from pydantic import Field, model_validator

from .base import BaseModel
from .planning import Long, Short

Account = Literal["TEXT", "AUDIO"]
Outcome = Literal["YES", "PARTIALLY", "NO"]
# Rótulos propostos na Spec 10: a verificar, realiza com apoio, realiza com autonomia.
Autonomy = Literal["TO_VERIFY", "WITH_SUPPORT", "AUTONOMOUS"]
SuggestionStatus = Literal["PENDING", "APPROVED", "REJECTED"]


class Transcript(BaseModel):
    """Metadados da fala. O áudio e a transcrição crua não são guardados."""

    duration_s: float = Field(ge=0)
    language: str
    transcriber: str  # "whisper:small"


class AdaptationOutcome(BaseModel):
    adaptation_id: str  # id da microadaptação no plano da execução
    applied: bool
    worked: Outcome | None = None  # só quando aplicada
    note: Short | None = None

    @model_validator(mode="after")
    def only_applied_has_outcome(self):
        if self.worked and not self.applied:
            raise ValueError("Informe o resultado só da adaptação aplicada.")
        return self


class StudentParticipation(BaseModel):
    student_id: str
    pseudonym: str | None = None  # preenchido pelo servidor
    attended: bool = True
    participated: Outcome | None = None
    completed_activity: Outcome | None = None
    needed_support: bool | None = None
    note: Short | None = None


class SuggestionBasis(BaseModel):
    kind: Literal["ADAPTATION", "PARTICIPATION", "ACCOUNT"]
    adaptation_id: str | None = None
    excerpt: str | None = None  # trecho já pseudonimizado do relato


class PeiSuggestion(BaseModel):
    """Proposta de atualização do PEI. Só vale depois da decisão do professor."""

    id: str  # pei_...
    record_id: str
    simulation_id: str
    student_id: str
    pseudonym: str
    text: str
    autonomy: Autonomy | None = None
    basis: list[SuggestionBasis] = Field(min_length=1)
    status: SuggestionStatus = "PENDING"
    created_at: str
    decided_at: str | None = None


class PostLessonRecord(BaseModel):
    schema_version: str = "1.0"
    id: str  # plr_...
    simulation_id: str
    account: str | None = None  # relato pseudonimizado
    account_source: Account = "TEXT"
    transcript: Transcript | None = None
    actual_duration_minutes: int | None = Field(None, ge=1, le=300)
    not_covered_pages: list[int] = Field(default_factory=list)
    unforeseen: Long | None = None  # o que mudou em relação ao planejado
    adaptations: list[AdaptationOutcome] = Field(default_factory=list)
    participation: list[StudentParticipation] = Field(default_factory=list)
    applied_any_adaptation: bool = False
    # Pessoas citadas no relato que o sistema não sabe ligar a um perfil.
    unlinked_mentions: list[str] = Field(default_factory=list)
    pei_suggestions: list[PeiSuggestion] = Field(default_factory=list)
    anonymization_audit_id: str | None = None
    created_at: str
    disclaimer: str = (
        "Sugestões pedagógicas geradas por IA. Não constituem diagnóstico. "
        "Revisão e decisão final são do professor."
    )


class PeiSuggestionDraft(BaseModel):
    student_id: str
    text: str
    autonomy: Autonomy | None = None
    basis: list[SuggestionBasis] = Field(min_length=1)


class PostLessonSynthesis(BaseModel):
    """Saída estruturada do agente que lê o registro pós-aula."""

    schema_version: str = "1.0"
    suggestions: list[PeiSuggestionDraft]
    latency_ms: float = 0
    is_fallback: bool = False
