"""Servidor público isolado. Não importar nem montar as rotas docentes aqui."""

import asyncio
import re
from contextlib import asynccontextmanager, suppress
from pathlib import Path
from time import time

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from pydantic import Field

from app.agents.practice import ITEMS, TutorHint, tutor
from app.agents.router import MockProvider
from app.api.body_limit import BodyLimit
from app.api.rate_limit import RateLimiter
from app.common import digest
from app.config import Settings
from app.db.database import Database
from app.db.practice import progress, purge_expired
from app.schemas.base import BaseModel

ASSETS = Path(__file__).parent / "portal"


class Answer(BaseModel):
    item: int = Field(ge=0, lt=len(ITEMS), strict=True)
    choice: int = Field(ge=0, strict=True)


async def active(conn, request):
    match = re.fullmatch(
        r"Bearer ([A-Za-z0-9_-]{43})", request.headers.get("authorization", "")
    )
    if match:
        rows = await conn.execute_fetchall(
            "SELECT * FROM practice_links WHERE token_hash=? AND expires>?",
            (digest(match[1]), int(time())),
        )
        if rows:
            if not request.app.state.limiter.allow(rows[0]["id"], request.app.state.limit):
                raise HTTPException(429, "Aguarde um minuto.")
            return rows[0]
    raise HTTPException(401, "Link inválido, expirado ou revogado.")


def create_portal(settings=None):
    settings = settings or Settings()
    db = Database(settings.database_path)
    limiter = RateLimiter()

    async def cleanup():
        while True:
            async with db.connection() as conn:
                await purge_expired(conn)
            limiter.prune()
            await asyncio.sleep(3600)

    @asynccontextmanager
    async def lifespan(app):
        await db.initialize()
        task = asyncio.create_task(cleanup())
        try:
            yield
        finally:
            task.cancel()
            with suppress(asyncio.CancelledError):
                await task

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.provider = MockProvider(settings.mock_latency_ms)
    app.state.limiter, app.state.limit = limiter, settings.rate_limit_per_min
    app.add_middleware(BodyLimit, max_body=1024, message="Envie apenas uma escolha.")

    @app.middleware("http")
    async def private_response(request: Request, call_next):
        if not limiter.allow(
            digest(request.client.host if request.client else "local"),
            settings.rate_limit_per_min * 60,  # Até uma turma no mesmo IP.
        ):
            response = JSONResponse({"detail": "Aguarde um minuto."}, 429)
        else:
            response = await call_next(request)
        response.headers.update(
            {
                "Cache-Control": "no-store",
                "Referrer-Policy": "no-referrer",
                "X-Content-Type-Options": "nosniff",
                "Content-Security-Policy": "default-src 'none'; script-src 'self'; connect-src 'self'; style-src 'self'; base-uri 'none'; frame-ancestors 'none'; form-action 'none'",
            }
        )
        return response

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return JSONResponse({"detail": "Resposta inválida."}, 422)

    @app.get("/aluno")
    async def page():
        return FileResponse(ASSETS / "index.html")

    @app.get("/aluno.js")
    async def script():
        return FileResponse(ASSETS / "aluno.js", media_type="application/javascript")

    @app.get("/aluno.css")
    async def style():
        return FileResponse(ASSETS / "aluno.css", media_type="text/css")

    @app.get("/practice")
    async def state(request: Request):
        async with db.connection() as conn:
            return await progress(conn, await active(conn, request))

    @app.post("/practice/answer")
    async def answer(request: Request, form: Answer):
        async with db.connection() as conn:
            await conn.execute("BEGIN IMMEDIATE")
            link = await active(conn, request)
            item = ITEMS[form.item]
            if form.choice >= len(item.options):
                raise HTTPException(422, "Escolha uma opção disponível.")
            before = await progress(conn, link)
            correct = item.key == form.choice
            if before["question"] and form.item == before["question"]["index"]:
                await conn.execute(
                    "INSERT OR IGNORE INTO practice_attempts VALUES(?,?,?,?)",
                    (link["id"], form.item, form.choice, int(correct)),
                )
            else:
                replay = await conn.execute_fetchall(
                    "SELECT 1 FROM practice_attempts WHERE link_id=? AND item=? AND choice=?",
                    (link["id"], form.item, form.choice),
                )
                if not replay:
                    raise HTTPException(409, "Responda à questão atual.")
            return {"correct": correct, "progress": await progress(conn, link)}

    @app.post("/practice/hint")
    async def hint(request: Request):
        async with db.connection() as conn:
            link = await active(conn, request)
            question = (await progress(conn, link))["question"]
            if not question:
                raise HTTPException(409, "Trilha concluída.")
            payload = {
                "item": question["index"],
                "errors": len(question["tried"]),
                "support": link["support"],
            }
        return await app.state.provider.generate(TutorHint, payload, tutor)

    return app


app = create_portal()
