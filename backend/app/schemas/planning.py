"""Contratos da ampliação (Spec 10): intenção, encontro, atividades e folhas.

O banco fixa identidade e vínculos. `content` e `canvas` ficam livres até o
quarteto pactuar o formato da folha e do mapa.
"""

from typing import Annotated, Any, Literal

from pydantic import Field, model_validator

from .base import BaseModel
from .classroom import ClassroomResource, NoiseLevel
from .student import EvidenceRef

Short = Annotated[str, Field(max_length=300)]
Long = Annotated[str, Field(max_length=4000)]

MaterialKind = Literal["LESSON", "EXAM", "SHEET"]
MaterialRole = Literal["LESSON", "REFERENCE", "EVIDENCE"]
MaterialOrigin = Literal["PRESET", "UPLOAD", "STUDENT_RECORD", "GENERATED"]
SheetKind = Literal["BASE", "ADAPTED"]
SheetStatus = Literal["DRAFT", "APPROVED"]


class PedagogicalIntent(BaseModel):
    schema_version: str = "1.0"
    stage: Short | None = None  # etapa ou modalidade: "EJA", "9º Ano EF"
    subject: Short | None = None  # componente
    theme: Short | None = None
    learning_objective: Long = Field(min_length=1)
    curriculum_skill: Short | None = None  # "EF09MA04", quando disponível
    assessment_evidence: Long | None = None  # como a aprendizagem será observada


class MapZone(BaseModel):
    id: Short = Field(min_length=1)  # estável dentro do mapa
    label: Short
    condition: Short | None = None  # "ruído perto da porta"


class Placement(BaseModel):
    student_id: str
    seat: Short | None = None
    zone_id: Short | None = None
    group: Short | None = None  # "dupla 3"
    description: Short | None = None  # sentido pedagógico: "próxima ao quadro"


class ResourceAllocation(BaseModel):
    resource: Short = Field(min_length=1)  # ClassroomResource ou rótulo livre
    quantity: int = Field(ge=0)
    used_by: Short | None = None  # "professor", "dupla", "aluno"


class RoomMap(BaseModel):
    zones: list[MapZone] = Field(default_factory=list, max_length=40)
    placements: list[Placement] = Field(default_factory=list, max_length=60)
    resources: list[ResourceAllocation] = Field(default_factory=list, max_length=40)
    # Coordenadas e avatares. Só a interface interpreta; o modelo não recebe.
    canvas: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def coherent(self):
        zones = [z.id for z in self.zones]
        students = [p.student_id for p in self.placements]
        if len(set(zones)) != len(zones):
            raise ValueError("Identifique cada zona uma vez.")
        if len(set(students)) != len(students):
            raise ValueError("Posicione cada aluno uma vez.")
        if any(p.zone_id and p.zone_id not in zones for p in self.placements):
            raise ValueError("O aluno aponta para uma zona que não está no mapa.")
        return self


class ClassroomLayout(BaseModel):
    """Disposição habitual da sala, reutilizada pelos encontros."""

    schema_version: str = "1.0"
    classroom_id: str
    room_map: RoomMap
    anonymization_audit_id: str | None = None
    updated_at: str | None = None  # None = nunca salva


class EncounterSetup(BaseModel):
    """Ajustes de um encontro. Campo nulo reutiliza o que a sala já tem."""

    schema_version: str = "1.0"
    present_count: int | None = Field(None, ge=1, le=60)
    duration_minutes: int | None = Field(None, ge=15, le=180)
    noise_level: NoiseLevel | None = None
    teaching_assistant_present: bool | None = None
    available_resources: list[ClassroomResource] | None = None
    room_map: RoomMap | None = None
    notes: Long | None = None


class EncounterSnapshot(EncounterSetup):
    """Configuração que a execução usou de fato."""

    room_map_origin: Literal["ENCOUNTER", "HABITUAL"] | None = None


class MaterialLocator(BaseModel):
    student_id: str | None = None  # de quem é a resposta, em EVIDENCE
    page_index: int | None = None
    question_id: str | None = None
    excerpt: str | None = None  # trecho já sanitizado


class MaterialUse(BaseModel):
    """Papel de um material em uma execução."""

    material_id: str  # les_..., exam_..., sht_...
    kind: MaterialKind
    role: MaterialRole
    origin: MaterialOrigin
    title: str | None = None
    content_hash: str | None = None  # identifica a versão usada
    locators: list[MaterialLocator] = Field(default_factory=list)
    note: Short | None = None
    snapshot: dict[str, Any] | None = None  # conteúdo da referência no aceite do run


class Activity(BaseModel):
    schema_version: str = "1.0"
    id: str  # act_...
    simulation_id: str
    page_index: int | None = None  # página do documento da aula
    position: int  # ordem na página, a partir de 1
    title: str
    description: str | None = None
    grouping: str | None = None  # "dupla", "individual"
    # Microadaptações do plano ligadas à atividade.
    adaptation_ids: list[str] = Field(default_factory=list)
    anonymization_audit_id: str | None = None
    created_at: str


class SheetOrigin(BaseModel):
    material_id: str | None = None  # documento ou folha de onde veio o conteúdo
    page_index: int | None = Field(None, ge=1)
    question_id: Short | None = None
    excerpt: Long | None = None


class SheetTeacherView(BaseModel):
    """Só para o professor. Nunca entra na cópia do estudante."""

    evidence: list[EvidenceRef] = Field(default_factory=list, max_length=20)
    observations: Long | None = None
    rationale: Long | None = None  # justificativa da personalização


class SheetVersion(BaseModel):
    schema_version: str = "1.0"
    id: str  # sht_...
    simulation_id: str
    activity_id: str
    kind: SheetKind
    base_sheet_id: str | None = None  # folha-base que esta versão personaliza
    derived_from: str | None = None  # versão anterior revisada
    status: SheetStatus = "DRAFT"
    title: str
    recipients: list[str] = Field(default_factory=list)  # ids de perfis; vazio = turma
    recipient_pseudonyms: list[str] = Field(default_factory=list)
    origin: SheetOrigin | None = None
    applied_supports: list[str] = Field(default_factory=list)
    content: dict[str, Any]  # enunciado, instruções e apoios da folha imprimível
    teacher_view: SheetTeacherView
    anonymization_audit_id: str | None = None
    created_at: str
    updated_at: str
    approved_at: str | None = None


class StudentSheetCopy(BaseModel):
    """Cópia imprimível: apenas o conteúdo da atividade."""

    schema_version: str = "1.0"
    sheet_id: str
    title: str
    content: dict[str, Any]
    approved_at: str
