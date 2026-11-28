import hashlib
import json
from enum import Enum

from pydantic import Field

from .base import BaseModel


class NoiseLevel(str, Enum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"


class ClassroomResource(str, Enum):
    WHITEBOARD = "whiteboard"
    PRINTED_HANDOUTS = "printed_handouts"
    PROJECTOR = "projector"
    INTERNET = "internet"
    INDIVIDUAL_TABLETS = "individual_tablets"
    AUDIO_SYSTEM = "audio_system"


class ClassroomContext(BaseModel):
    schema_version: str = "1.0"
    id: str
    name: str
    grade_level: str  # "8º Ano EF"
    subject: str  # "Matemática"
    duration_minutes: int = Field(ge=15, le=180)  # padrão 50
    student_count: int = Field(ge=1, le=60)  # padrão 38
    noise_level: NoiseLevel = NoiseLevel.HIGH
    available_resources: list[ClassroomResource]
    teaching_assistant_present: bool = False
    notes: str = ""
    is_preset: bool = False

    def constraint_fingerprint(self) -> str:
        """Hash estável dos campos que afetam o Juiz. Usado em cache/switch-context."""
        fields = self.model_dump(
            mode="json",
            include={
                "duration_minutes",
                "student_count",
                "noise_level",
                "available_resources",
                "teaching_assistant_present",
            },
        )
        fields["available_resources"] = sorted(set(fields["available_resources"]))
        return hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest()
