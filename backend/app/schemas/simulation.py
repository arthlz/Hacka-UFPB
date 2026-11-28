from enum import Enum
from typing import Literal

from pydantic import Field

from .base import BaseModel
from .classroom import ClassroomResource
from .student import EvidenceRef, Severity


class FrictionSeverity(str, Enum):
    BLOCKER = "BLOCKER"
    FRICTION = "FRICTION"
    OK = "OK"


class PageFrictionPoint(BaseModel):
    page_index: int
    severity: FrictionSeverity
    barrier_category: str
    why_it_breaks: str
    linked_exam_evidence: EvidenceRef | None = None
    internal_monologue_quote: str = Field(max_length=140)
    confidence: float = Field(ge=0.0, le=1.0)


class StudentSimulationFeedback(BaseModel):
    schema_version: str = "1.0"
    student_id: str
    pseudonym: str
    cognitive_profile: str
    overall_risk: Severity
    friction_points: list[PageFrictionPoint]
    latency_ms: float
    is_fallback: bool = False


class ClassAgentFeedback(BaseModel):
    schema_version: str = "1.0"
    bncc_alignment_notes: str
    estimated_pace_minutes: int
    collective_bottlenecks: list[str]
    pages_at_risk: list[int] = []
    latency_ms: float
    is_fallback: bool = False


class MicroAdaptation(BaseModel):
    id: str  # "ma_3_1"
    page_index: int
    target_pseudonyms: list[str]  # ["[ALUNO_A]"] ou ["TURMA"]
    action_title: str
    concrete_instruction: str  # passo a passo executável
    uses_only_allowed_resources: bool
    required_resources: list[ClassroomResource]
    estimated_extra_prep_minutes: int = Field(ge=0)
    priority: Literal["MUST", "SHOULD", "NICE"] = "SHOULD"
    success_criterion: str = ""  # como o professor sabe que funcionou
    fallback_if_unavailable: str = ""  # plano B com recursos garantidos


class ConstraintViolation(BaseModel):
    rule_id: str  # "NO_INTERNET_APPS"
    adaptation_id: str | None = None
    detail: str
    action: Literal["rejected", "repaired", "flagged"]


class PageJudgeSummary(BaseModel):
    page_index: int
    original_excerpt: str  # sanitizado, curto
    risk_level: Severity
    blocked_students: list[str]  # pseudônimos
    adapted_plan_for_page: str
    micro_adaptations: list[MicroAdaptation]
    assumptions: list[str] = []  # o que o Juiz assumiu, explícito


class SimulationTelemetry(BaseModel):
    schema_version: str = "1.0"
    total_latency_ms: float
    anonymization_ms: float
    parallel_roleplay_ms: float
    judge_ms: float
    total_input_tokens: int
    total_output_tokens: int
    by_tier: dict[str, dict]  # {"fast_text": {"calls": 5, "tokens_in": ...}}
    cache_hits: int = 0
    estimated_cost_usd: float
    estimated_cost_brl: float
    usd_to_brl: float
    is_fallback: bool = False
    provider: str = "mock"


class JudgeSynthesisOutput(BaseModel):
    schema_version: str = "1.0"
    simulation_id: str
    classroom_context_id: str
    context_fingerprint: str
    hard_constraints_applied: list[str]  # rule_ids
    rejected_utopian_ideas: list[str]
    constraint_violations: list[ConstraintViolation] = []
    consolidated_lesson_plan: str
    plan_total_minutes: int
    page_by_page_plan: list[PageJudgeSummary]
    living_pei_updates: dict[str, list[str]]  # {"[ALUNO_A]": ["..."]}
    reused_parallel_feedback: bool = False
    disclaimer: str = (
        "Sugestões pedagógicas geradas por IA. Não constituem diagnóstico. "
        "Revisão e decisão final são do professor."
    )
    telemetry: SimulationTelemetry
