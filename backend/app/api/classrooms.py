import json

from fastapi import APIRouter, Query, Request
from pydantic import Field

from app.agents.constraints import derive_rules
from app.agents.room_reader import read_room, seat_grid
from app.api.planning import sanitized
from app.api.storage import require
from app.common import ApiProblem, new_id
from app.db import repositories
from app.privacy_gate.service import save_audit
from app.schemas.base import BaseModel
from app.schemas.classroom import (
    ClassroomContext,
    ClassroomResource,
    NoiseLevel,
)
from app.schemas.room import PhotoSignals, RoomFeatures, RoomReading

router = APIRouter(prefix="/api/classrooms")


class ClassroomInput(BaseModel):
    schema_version: str = "1.0"
    name: str
    grade_level: str
    subject: str
    duration_minutes: int = Field(50, ge=15, le=180)
    student_count: int = Field(38, ge=1, le=60)
    noise_level: NoiseLevel = NoiseLevel.HIGH
    available_resources: list[ClassroomResource]
    teaching_assistant_present: bool = False
    notes: str = ""
    is_preset: bool = False


class ClassroomUpdate(BaseModel):
    name: str | None = None
    grade_level: str | None = None
    subject: str | None = None
    duration_minutes: int | None = Field(None, ge=15, le=180)
    student_count: int | None = Field(None, ge=1, le=60)
    noise_level: NoiseLevel | None = None
    available_resources: list[ClassroomResource] | None = None
    teaching_assistant_present: bool | None = None
    notes: str | None = None


class RoomReadingInput(BaseModel):
    photos: list[PhotoSignals] = Field(min_length=1, max_length=6)
    # O professor conferiu que as fotos mostram a sala vazia.
    attested_no_people: bool = False


TEXT_FIELDS = {"name", "grade_level", "subject", "notes"}


async def scrubbed(conn, fields):
    """Nome, série, disciplina e observações da turma são texto livre do professor."""
    text = {key: value for key, value in fields.items() if key in TEXT_FIELDS}
    clean, audit = sanitized(text)
    if audit:
        await save_audit(conn, audit, "classroom")
    return fields | clean


def described(ctx: ClassroomContext):
    return {
        "schema_version": "1.0",
        "classroom": ctx.model_dump(mode="json"),
        "constraint_fingerprint": ctx.constraint_fingerprint(),
        "active_rules": sorted(derive_rules(ctx)),
    }


@router.get("")
async def list_classrooms(
    request: Request,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    async with request.app.state.db.connection() as conn:
        rows = await conn.execute_fetchall(
            "SELECT body FROM classrooms ORDER BY rowid LIMIT ? OFFSET ?",
            (limit, offset),
        )
        count = await conn.execute_fetchall("SELECT count(*) FROM classrooms")
    return {
        "schema_version": "1.0",
        "items": [json.loads(row[0]) for row in rows],
        "total": count[0][0],
        "limit": limit,
        "offset": offset,
    }


@router.get("/{classroom_id}")
async def get_classroom(request: Request, classroom_id: str):
    async with request.app.state.db.connection() as conn:
        body = await require(conn, "classrooms", classroom_id)
    return described(ClassroomContext.model_validate(body))


@router.post("", status_code=201)
async def create_classroom(request: Request, form: ClassroomInput):
    async with request.app.state.db.connection() as conn:
        fields = await scrubbed(conn, form.model_dump())
        ctx = ClassroomContext(id=new_id("cls"), **fields)
        await conn.execute(
            "INSERT INTO classrooms(id,body) VALUES(?,?)",
            (ctx.id, ctx.model_dump_json()),
        )
    return described(ctx)


@router.put("/{classroom_id}")
async def update_classroom(request: Request, classroom_id: str, form: ClassroomUpdate):
    async with request.app.state.db.connection() as conn:
        body = await require(conn, "classrooms", classroom_id)
        changes = await scrubbed(conn, form.model_dump(exclude_none=True, mode="json"))
        ctx = ClassroomContext.model_validate(body | changes)
        await conn.execute(
            "UPDATE classrooms SET body=? WHERE id=?",
            (ctx.model_dump_json(), classroom_id),
        )
    return described(ctx)


@router.post("/{classroom_id}/room-reading")
async def room_reading(request: Request, classroom_id: str, form: RoomReadingInput):
    """Lê as medidas das fotos da sala vazia e propõe o preenchimento. Não grava."""
    if any(photo.faces_found for photo in form.photos):
        raise ApiProblem(
            422,
            "ROOM_PHOTO_HAS_PEOPLE",
            "Uma das fotos mostra pessoas. Envie fotos da sala vazia.",
        )
    if not form.attested_no_people:
        raise ApiProblem(
            409,
            "PRIVACY_REVIEW_REQUIRED",
            "Confirme que as fotos mostram a sala vazia, sem pessoas.",
        )
    async with request.app.state.db.connection() as conn:
        room = ClassroomContext.model_validate(
            await require(conn, "classrooms", classroom_id)
        )
        layout = await repositories.get_layout(conn, classroom_id)
    rows, cols = seat_grid(room.student_count)
    try:
        current = RoomFeatures.model_validate(layout.room_map.canvas.get("features"))
    except ValueError:
        current = RoomFeatures(
            rows=rows,
            cols=cols,
            board=ClassroomResource.WHITEBOARD in room.available_resources,
        )
    payload = {
        # Só os campos que limitam o plano: o texto livre da turma não entra.
        "classroom": room.model_dump(
            mode="json",
            include={"id", "student_count", "noise_level", "available_resources"},
        ),
        "current": current.model_dump(),
        "photos": [
            photo.model_dump(include={"luma", "saturation", "hue"})
            for photo in form.photos
        ],
    }
    return await request.app.state.provider.generate(RoomReading, payload, read_room)
