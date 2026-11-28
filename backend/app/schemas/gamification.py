"""Contratos da gamificação (Spec 11): adaptação, conquistas e perfil de jogo.

Não fazem parte dos contratos congelados da Spec 00. O perfil guarda apenas
contadores; a adaptação é derivada por código e nunca expõe diagnóstico.
"""

from typing import Literal

from pydantic import Field

from .base import BaseModel

SupportMode = Literal["read", "example", "steps"]
Pace = Literal["short", "normal"]
VisualDensity = Literal["standard", "reduced"]
MotionPreference = Literal["standard", "reduced"]
FeedbackTone = Literal["calm", "warm"]


class GameAdaptation(BaseModel):
    """Ajustes derivados do mapa de lacunas e dos gatilhos sensoriais."""

    support: SupportMode
    pace: Pace
    visual_density: VisualDensity
    motion: MotionPreference
    timer_enabled: bool = False
    retry_unlimited: bool = True
    encourage_breaks: bool = False
    feedback_tone: FeedbackTone
    rationale: str


class Badge(BaseModel):
    id: str
    title: str
    description: str


class GameProfile(BaseModel):
    """Estado persistente do aluno. `level` é derivado e nunca gravado."""

    schema_version: str = "1.0"
    student_id: str
    xp: int = Field(ge=0)
    streak_days: int = Field(ge=0)
    best_streak_days: int = Field(ge=0)
    last_active_day: str | None = None  # "YYYY-MM-DD" (UTC)
    sessions_completed: int = Field(ge=0)
    perfect_sessions: int = Field(ge=0)
    badges: list[str] = Field(default_factory=list)
    created_at: str
    updated_at: str


class GameSummary(BaseModel):
    """Resumo devolvido ao aluno. Nunca traz pseudônimo, perfil ou evidências."""

    level: int
    xp: int
    xp_in_level: int
    xp_to_next: int
    streak_days: int
    best_streak_days: int
    badges: list[Badge]
    next_badges: list[Badge]
    adaptation: GameAdaptation
    encouragement: str