"""Caracterização física da sala a partir de fotos da sala vazia.

A foto não sai do navegador: ele mede claridade e cor numa grade e envia só os
números. As pessoas na foto não cabem nessa grade.
"""

from typing import Literal

from pydantic import Field, model_validator

from .base import BaseModel
from .classroom import ClassroomResource, NoiseLevel

GRID_COLS, GRID_ROWS = 16, 12
RoomSide = Literal["left", "right", "none"]
Cells = list[int]


class PhotoSignals(BaseModel):
    """Medidas de uma foto, célula a célula, da esquerda para a direita e de cima para baixo."""

    width: int = Field(ge=1, le=20000)
    height: int = Field(ge=1, le=20000)
    luma: Cells  # 0 a 255
    saturation: Cells  # 0 a 255
    hue: Cells  # 0 a 359
    faces_checked: bool = False  # o navegador conseguiu procurar rostos
    faces_found: int = Field(0, ge=0)

    @model_validator(mode="after")
    def full_grid(self):
        size = GRID_COLS * GRID_ROWS
        limits = (("luma", 255), ("saturation", 255), ("hue", 359))
        for name, top in limits:
            values = getattr(self, name)
            if len(values) != size or any(not 0 <= v <= top for v in values):
                raise ValueError("Grade de medidas da foto inválida.")
        return self


class RoomFeatures(BaseModel):
    """Mobiliário, layout e ambiente. A interface guarda em `RoomMap.canvas`."""

    rows: int = Field(4, ge=1, le=8)  # fileiras de carteiras
    cols: int = Field(5, ge=1, le=8)
    board: bool = True
    teacher_desk: bool = True
    door: RoomSide = "right"  # lado do quadro em que fica a porta
    windows: RoomSide = "left"
    window_count: int = Field(2, ge=0, le=4)
    floor: Literal["wood", "tile"] = "wood"
    lighting: Literal["dim", "even", "bright"] = "even"
    glare: Literal["none", "board", "windows"] = "none"
    outlets: bool = True  # tomadas ao alcance


class RoomFinding(BaseModel):
    field: str  # campo de RoomFeatures ou de ClassroomContext
    # PHOTO: medido na foto. DECLARED: não aparece em foto, vale o que a turma já tinha.
    basis: Literal["PHOTO", "DECLARED"]
    confidence: float = Field(ge=0.0, le=1.0)
    note: str = Field(max_length=300)


class RoomReading(BaseModel):
    """Proposta de preenchimento. Nada é salvo antes de o professor revisar."""

    schema_version: str = "1.0"
    classroom_id: str
    photo_count: int
    features: RoomFeatures
    noise_level: NoiseLevel
    student_count: int
    available_resources: list[ClassroomResource]
    findings: list[RoomFinding]
    requires_human_review: bool = True
    latency_ms: float = 0
    is_fallback: bool = False
