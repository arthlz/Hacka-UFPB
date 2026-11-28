from typing import Literal

from pydantic import Field

from .base import BaseModel

PiiType = Literal[
    "PERSON",
    "CPF",
    "SCHOOL_ID",
    "EMAIL",
    "PHONE",
    "ORG",
    "ADDRESS",
    "DATE_OF_BIRTH",
    "OTHER",
]


class PiiEntityMatch(BaseModel):
    entity_type: PiiType
    detector: Literal["regex", "ner", "context_rule", "manual"]
    confidence: float = Field(ge=0.0, le=1.0)
    original_span: tuple[int, int]  # offsets no texto de entrada
    sanitized_span: tuple[int, int]  # offsets no texto sanitizado
    masked_preview: str  # "Ma*** Si***" (nunca o valor cru)
    replacement_token: str  # "[ALUNO_A]", "[CPF_REMOVIDO]"


class AnonymizationResult(BaseModel):
    schema_version: str = "1.0"
    audit_id: str  # aud_...
    mode: Literal["fast_regex", "full_ner"]
    sanitized_text: str
    masked_text: str | None = None  # entrada com spans trocados pela máscara exibível
    entities_removed: list[PiiEntityMatch]
    entity_counts: dict[str, int]  # {"PERSON": 2, "CPF": 1}
    token_map_hash: str  # SHA-256 do mapa de aliases (não reversível no retorno)
    latency_ms: float
    latency_breakdown: dict[str, float]  # {"extract": 3.1, "regex": 1.2, "ner": 41.0}
    residual_risk_notes: list[str]  # ex.: "Possível nome manuscrito em imagem"
    requires_human_review: bool
