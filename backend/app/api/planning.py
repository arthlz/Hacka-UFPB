"""Mapa da sala, atividades e folhas de uma execução (Spec 10)."""

import json
import re
from typing import Any

from fastapi import APIRouter, Header, Query, Request
from pydantic import Field, ValidationError

from app.api.storage import fingerprint, lookup_key, require, save_key
from app.db import repositories
from app.privacy_gate.alias_registry import SessionAliasRegistry
from app.privacy_gate.anonymizer import ensure_safe, scrub
from app.privacy_gate.service import save_audit
from app.schemas.base import BaseModel
from app.schemas.classroom import ClassroomContext
from app.schemas.planning import (
    EncounterSetup,
    EncounterSnapshot,
    RoomMap,
    SheetKind,
    SheetOrigin,
    SheetStatus,
    SheetTeacherView,
    Short,
)

router = APIRouter(prefix="/api")

# Ids opacos passam intactos: o scrub leria sequências de dígitos como telefone.
OPAQUE_ID = re.compile(r"(?:cls|stu|les|sim|act|sht|aud|exam|plr|pei|ma)_\w+")


class ReferenceInput(BaseModel):
    material_id: str
    note: Short | None = None


class ActivityInput(BaseModel):
    title: Short = Field(min_length=1)
    page_index: int | None = Field(None, ge=1)
    description: str | None = Field(None, max_length=4000)
    grouping: Short | None = None
    adaptation_ids: list[str] = Field(default_factory=list, max_length=20)


class SheetInput(BaseModel):
    kind: SheetKind
    title: Short = Field(min_length=1)
    content: dict[str, Any]
    recipients: list[str] = Field(default_factory=list, max_length=10)
    base_sheet_id: str | None = None
    derived_from: str | None = None
    origin: SheetOrigin | None = None
    applied_supports: list[Short] = Field(default_factory=list, max_length=20)
    teacher_view: SheetTeacherView = SheetTeacherView()


class SheetUpdate(BaseModel):
    title: Short | None = Field(None, min_length=1)
    content: dict[str, Any] | None = None
    recipients: list[str] | None = Field(None, max_length=10)
    origin: SheetOrigin | None = None
    applied_supports: list[Short] | None = Field(None, max_length=20)
    teacher_view: SheetTeacherView | None = None


def sanitized(tree, registry=None):
    """Passa todo texto livre pelo Privacy Gate. Devolve a cópia e a auditoria."""
    tree = json.loads(json.dumps(tree))
    slots, pending = [], [tree]
    while pending:
        node = pending.pop()
        for key, value in node.items() if isinstance(node, dict) else enumerate(node):
            if isinstance(value, (dict, list)):
                pending.append(value)
            elif isinstance(value, str) and not OPAQUE_ID.fullmatch(value):
                slots.append((node, key))
    audit = None
    if slots:
        # Um só scrub mantém os tokens coerentes entre os campos, como no upload da aula.
        texts = [node[key].replace("\f", " ") for node, key in slots]
        registry = registry or SessionAliasRegistry(scope="lesson")
        audit = scrub("\f".join(texts), registry)
        clean = audit.sanitized_text.split("\f")
        for (node, key), text in zip(slots, clean, strict=True):
            node[key] = text
    # As chaves de objetos livres não passam pelo scrub; os canários cobrem o conjunto.
    ensure_safe(json.dumps(tree, ensure_ascii=False))
    return tree, audit


def revalidated(model, tree):
    """Um token pode ser mais longo que o texto trocado; os limites valem de novo."""
    try:
        return model.model_validate(tree)
    except ValidationError:
        raise repositories.invalid("Confira os campos enviados.") from None


def page(items, limit, offset):
    return {
        "schema_version": "1.0",
        "items": items[offset : offset + limit],
        "total": len(items),
        "limit": limit,
        "offset": offset,
    }


async def planning_snapshot(conn, form, classroom, lesson, students, base=None):
    """Intenção, encontro e materiais que a execução preserva, mais a sala efetiva."""
    if base:
        # Troca de sala: mesma intenção e referências. Os ajustes eram do encontro anterior.
        intent, encounter, audit = base.get("intent"), None, None
        references = [
            m for m in repositories.materials_of(base) if m.role == "REFERENCE"
        ]
    else:
        tree, audit = sanitized(
            form.model_dump(mode="json", include={"intent", "encounter", "references"})
        )
        intent = tree["intent"]
        encounter = tree["encounter"] and revalidated(EncounterSetup, tree["encounter"])
        ids = [lesson["id"], *(r["material_id"] for r in tree["references"])]
        if len(set(ids)) != len(ids):
            raise repositories.invalid("Informe cada material uma vez.")
        references = [
            await repositories.reference_material(conn, r["material_id"], r["note"])
            for r in tree["references"]
        ]
    room_map, origin = encounter and encounter.room_map, "ENCOUNTER"
    if room_map:
        await repositories.check_room_map(conn, classroom["id"], room_map)
    else:
        layout = await repositories.get_layout(conn, classroom["id"])
        room_map, origin = (
            (layout.room_map, "HABITUAL") if layout.updated_at else (None, None)
        )
    snapshot = None
    if encounter or room_map:
        adjustments = (encounter or EncounterSetup()).model_dump(exclude={"room_map"})
        snapshot = EncounterSnapshot(
            **adjustments, room_map=room_map, room_map_origin=origin
        )
        overrides = {
            "student_count": snapshot.present_count,
            "duration_minutes": snapshot.duration_minutes,
            "noise_level": snapshot.noise_level,
            "teaching_assistant_present": snapshot.teaching_assistant_present,
            "available_resources": snapshot.available_resources,
        }
        # O Juiz valida o plano contra as condições daquele dia, não as habituais.
        classroom = ClassroomContext.model_validate(
            classroom | {k: v for k, v in overrides.items() if v is not None}
        ).model_dump(mode="json")
    if audit:
        await save_audit(conn, audit, "planning")
    materials = repositories.derive_materials(lesson, students) + references
    return {
        "classroom": classroom,
        "intent": intent,
        "encounter": snapshot and snapshot.model_dump(mode="json"),
        "materials": [m.model_dump(mode="json") for m in materials],
        "planning_audit_id": audit.audit_id if audit else None,
    }


@router.get("/classrooms/{classroom_id}/layout")
async def get_layout(request: Request, classroom_id: str):
    async with request.app.state.db.connection() as conn:
        await require(conn, "classrooms", classroom_id)
        return await repositories.get_layout(conn, classroom_id)


@router.put("/classrooms/{classroom_id}/layout")
async def put_layout(request: Request, classroom_id: str, form: RoomMap):
    tree, audit = sanitized(form.model_dump(mode="json"))
    async with request.app.state.db.connection() as conn:
        await conn.execute("BEGIN IMMEDIATE")
        await require(conn, "classrooms", classroom_id)
        if audit:
            await save_audit(conn, audit, "planning")
        return await repositories.save_layout(
            conn,
            classroom_id,
            revalidated(RoomMap, tree),
            anonymization_audit_id=audit and audit.audit_id,
        )


@router.get("/simulations/{sid}/materials")
async def materials(request: Request, sid: str, status: SheetStatus | None = None):
    """Ver materiais: o que entrou na execução e as folhas de cada atividade."""
    async with request.app.state.db.connection() as conn:
        simulation = await repositories.get_simulation(conn, sid)
        activities = await repositories.list_activities(conn, sid)
        sheets = await repositories.list_sheets(conn, simulation_id=sid, status=status)
    return {
        "schema_version": "1.0",
        "simulation_id": sid,
        "intent": simulation.get("intent"),
        "used": [
            m.model_dump(mode="json", exclude={"snapshot"})
            for m in repositories.materials_of(simulation)
        ],
        "activities": [
            {
                "activity": activity,
                "sheets": [s for s in sheets if s.activity_id == activity.id],
            }
            for activity in activities
        ],
    }


@router.get("/simulations/{sid}/activities")
async def list_activities(
    request: Request,
    sid: str,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    async with request.app.state.db.connection() as conn:
        await repositories.get_simulation(conn, sid)
        return page(await repositories.list_activities(conn, sid), limit, offset)


@router.post("/simulations/{sid}/activities", status_code=201)
async def create_activity(
    request: Request,
    sid: str,
    form: ActivityInput,
    idempotency_key: str | None = Header(None),
):
    sig = fingerprint([sid, form.model_dump()])
    tree, audit = sanitized(form.model_dump())
    form = revalidated(ActivityInput, tree)
    async with request.app.state.db.connection() as conn:
        await conn.execute("BEGIN IMMEDIATE")
        existing = await lookup_key(conn, "activities", idempotency_key, sig)
        if existing:
            return await repositories.get_activity(conn, existing)
        simulation = await repositories.get_simulation(conn, sid)
        if audit:
            await save_audit(conn, audit, "planning")
        activity = await repositories.create_activity(
            conn,
            simulation,
            **form.model_dump(),
            anonymization_audit_id=audit and audit.audit_id,
        )
        await save_key(conn, "activities", idempotency_key, sig, activity.id)
        return activity


@router.get("/activities/{activity_id}")
async def get_activity(request: Request, activity_id: str):
    async with request.app.state.db.connection() as conn:
        return await repositories.get_activity(conn, activity_id)


@router.delete("/activities/{activity_id}")
async def delete_activity(request: Request, activity_id: str):
    async with request.app.state.db.connection() as conn:
        await repositories.get_activity(conn, activity_id)
        await repositories.delete_activity(conn, activity_id)
    return {"schema_version": "1.0", "deleted": True}


@router.get("/activities/{activity_id}/sheets")
async def list_sheets(
    request: Request,
    activity_id: str,
    status: SheetStatus | None = None,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    async with request.app.state.db.connection() as conn:
        await repositories.get_activity(conn, activity_id)
        sheets = await repositories.list_sheets(
            conn, activity_id=activity_id, status=status
        )
    return page(sheets, limit, offset)


@router.post("/activities/{activity_id}/sheets", status_code=201)
async def create_sheet(
    request: Request,
    activity_id: str,
    form: SheetInput,
    idempotency_key: str | None = Header(None),
):
    sig = fingerprint([activity_id, form.model_dump()])
    tree, audit = sanitized(form.model_dump())
    form = revalidated(SheetInput, tree)
    async with request.app.state.db.connection() as conn:
        await conn.execute("BEGIN IMMEDIATE")
        existing = await lookup_key(conn, "sheets", idempotency_key, sig)
        if existing:
            return await repositories.get_sheet(conn, existing)
        activity = await repositories.get_activity(conn, activity_id)
        simulation = await repositories.get_simulation(conn, activity.simulation_id)
        if audit:
            await save_audit(conn, audit, "planning")
        sheet = await repositories.create_sheet(
            conn,
            simulation,
            activity,
            **form.model_dump(),
            anonymization_audit_id=audit and audit.audit_id,
        )
        await save_key(conn, "sheets", idempotency_key, sig, sheet.id)
        return sheet


@router.get("/sheets/{sheet_id}")
async def get_sheet(request: Request, sheet_id: str):
    async with request.app.state.db.connection() as conn:
        return await repositories.get_sheet(conn, sheet_id)


@router.put("/sheets/{sheet_id}")
async def update_sheet(request: Request, sheet_id: str, form: SheetUpdate):
    tree, audit = sanitized(form.model_dump(exclude_none=True))
    changes = revalidated(SheetUpdate, tree).model_dump(exclude_none=True)
    async with request.app.state.db.connection() as conn:
        await conn.execute("BEGIN IMMEDIATE")
        sheet = await repositories.get_sheet(conn, sheet_id)
        simulation = await repositories.get_simulation(conn, sheet.simulation_id)
        if audit:
            changes["anonymization_audit_id"] = audit.audit_id
            await save_audit(conn, audit, "planning")
        return await repositories.update_sheet(conn, simulation, sheet, changes)


@router.post("/sheets/{sheet_id}/approve")
async def approve_sheet(request: Request, sheet_id: str):
    async with request.app.state.db.connection() as conn:
        await conn.execute("BEGIN IMMEDIATE")
        sheet = await repositories.get_sheet(conn, sheet_id)
        return await repositories.approve_sheet(conn, sheet)


@router.get("/sheets/{sheet_id}/student-copy")
async def student_copy(request: Request, sheet_id: str):
    async with request.app.state.db.connection() as conn:
        return repositories.student_copy(await repositories.get_sheet(conn, sheet_id))


@router.delete("/sheets/{sheet_id}")
async def delete_sheet(request: Request, sheet_id: str):
    async with request.app.state.db.connection() as conn:
        await conn.execute("BEGIN IMMEDIATE")
        await repositories.delete_sheet(
            conn, await repositories.get_sheet(conn, sheet_id)
        )
    return {"schema_version": "1.0", "deleted": True}
