import json

from fastapi import APIRouter, Query, Request
from pydantic import Field

from app.agents.constraints import derive_rules
from app.api.storage import require
from app.common import new_id
from app.schemas.base import BaseModel
from app.schemas.classroom import (
    ClassroomContext,
    ClassroomResource,
    NoiseLevel,
)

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
    ctx = ClassroomContext(id=new_id("cls"), **form.model_dump())
    async with request.app.state.db.connection() as conn:
        await conn.execute(
            "INSERT INTO classrooms(id,body) VALUES(?,?)",
            (ctx.id, ctx.model_dump_json()),
        )
    return described(ctx)


@router.put("/{classroom_id}")
async def update_classroom(request: Request, classroom_id: str, form: ClassroomUpdate):
    async with request.app.state.db.connection() as conn:
        body = await require(conn, "classrooms", classroom_id)
        changes = form.model_dump(exclude_none=True, mode="json")
        ctx = ClassroomContext.model_validate(body | changes)
        await conn.execute(
            "UPDATE classrooms SET body=? WHERE id=?",
            (ctx.model_dump_json(), classroom_id),
        )
    return described(ctx)
