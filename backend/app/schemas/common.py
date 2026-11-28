from enum import Enum

from pydantic import Field

from .base import BaseModel


class SimulationStatus(str, Enum):
    CREATED = "CREATED"
    ANONYMIZING = "ANONYMIZING"
    SIMULATING_PARALLEL = "SIMULATING_PARALLEL"
    JUDGING_CONSTRAINTS = "JUDGING_CONSTRAINTS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class ApiError(BaseModel):
    schema_version: str = "1.0"
    code: str  # ex.: "PRIVACY_GATE_FAILED", "LESSON_TOO_LARGE"
    message: str  # pt-BR, acionável para o professor
    details: dict | None = None
    request_id: str
    retryable: bool = False


class SimulationEventType(str, Enum):
    STATUS_CHANGED = "STATUS_CHANGED"
    AGENT_COMPLETED = "AGENT_COMPLETED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    HEARTBEAT = "HEARTBEAT"


class SimulationEvent(BaseModel):
    schema_version: str = "1.0"
    event_id: str  # evt_...; usado em Last-Event-ID
    simulation_id: str
    type: SimulationEventType
    status: SimulationStatus
    progress_pct: int = Field(ge=0, le=100)
    message: str  # pt-BR, exibível na UI
    agent: str | None = None  # ex.: "student:stu_tea"
    payload: dict = Field(default_factory=dict)
    emitted_at: str  # ISO-8601 UTC
