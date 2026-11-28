"""Emissão privada de links; este router NÃO é montado no servidor do aluno."""

import secrets
from time import time
from typing import Literal

from fastapi import APIRouter, Depends, Header, Request, Response
from pydantic import Field

from app.agents.practice import TRACK, support_for
from app.api.storage import require
from app.common import ApiProblem, digest, new_id
from app.db.practice import progress, purge_expired
from app.schemas.base import BaseModel


def teacher(request: Request, response: Response, authorization: str = Header("")):
    key = request.app.state.settings.practice_teacher_key
    if (
        not key
        or not key.get_secret_value()
        or not secrets.compare_digest(
            authorization.encode(), f"Bearer {key.get_secret_value()}".encode()
        )
    ):
        raise ApiProblem(403, "FORBIDDEN", "Acesso docente necessário.")
    response.headers["Cache-Control"] = "no-store"


router = APIRouter(prefix="/api/practice-links", dependencies=[Depends(teacher)])


class Assignment(BaseModel):
    student_id: str = Field(min_length=1, max_length=100)
    hours: int = Field(default=24, ge=1, le=168)
    support: Literal["steps", "read", "example"] | None = None


@router.post("", status_code=201)
async def assign(request: Request, form: Assignment):
    async with request.app.state.db.connection() as conn:
        await conn.execute("BEGIN IMMEDIATE")
        await purge_expired(conn)
        student = await require(conn, "students", form.student_id)
        token, link_id = secrets.token_urlsafe(32), new_id("prc")
        expires = int(time()) + form.hours * 3600
        await conn.execute(
            "INSERT INTO practice_links(id,token_hash,student_id,track,support,expires)"
            " VALUES(?,?,?,?,?,?)",
            (
                link_id,
                digest(token),
                form.student_id,
                TRACK,
                form.support or support_for(student),
                expires,
            ),
        )
    origin = request.app.state.settings.student_portal_origin.rstrip("/")
    return {"id": link_id, "url": f"{origin}/aluno#{token}", "expires": expires}


@router.get("/{link_id}")
async def report(request: Request, link_id: str):
    async with request.app.state.db.connection() as conn:
        rows = await conn.execute_fetchall(
            "SELECT * FROM practice_links WHERE id=? AND expires>?",
            (link_id, int(time())),
        )
        if not rows:
            raise ApiProblem(404, "NOT_FOUND", "Atividade não encontrada.")
        state = await progress(conn, rows[0])
        items = await conn.execute_fetchall(
            "SELECT item, sum(correct) AS correct, count(*) - sum(correct) AS errors"
            " FROM practice_attempts WHERE link_id=? GROUP BY item ORDER BY item", (link_id,)
        )
        return {**state, "items": [dict(row) for row in items]}


@router.delete("/{link_id}", status_code=204)
async def revoke(request: Request, link_id: str):
    async with request.app.state.db.connection() as conn:
        await conn.execute("DELETE FROM practice_links WHERE id=?", (link_id,))
