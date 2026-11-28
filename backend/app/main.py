import json
from contextlib import asynccontextmanager
from time import monotonic
from urllib.parse import urlparse

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.agents.jobs import Jobs
from app.agents.router import MockProvider
from app.api.body_limit import BodyLimit
from app.common import ApiProblem, new_id
from app.config import Settings
from app.db.database import Database
from app.db.seed import seed
from app.schemas.common import ApiError


def create_app(settings=None):
    settings = settings or Settings()
    db = Database(settings.database_path)

    @asynccontextmanager
    async def lifespan(app):
        await db.initialize()
        await seed(db)
        app.state.started = monotonic()
        await app.state.jobs.recover()
        try:
            yield
        finally:
            await app.state.jobs.stop()

    app = FastAPI(title="Simulador Agêntico de Sala de Aula", lifespan=lifespan)
    app.state.db, app.state.provider, app.state.settings = db, MockProvider(), settings
    app.state.jobs = Jobs(db)
    app.add_middleware(BodyLimit)
    origins = {settings.frontend_origin}
    parsed = urlparse(settings.frontend_origin)
    if parsed.hostname in {"localhost", "127.0.0.1"}:
        # A demo local pode ser aberta pelos dois nomes de loopback.
        origins |= {
            f"{parsed.scheme}://{host}:{parsed.port or 3000}"
            for host in ("localhost", "127.0.0.1")
        }
    app.add_middleware(
        CORSMiddleware,
        allow_origins=sorted(origins),
        allow_methods=["GET", "POST", "DELETE", "PUT"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_id(request: Request, call_next):
        request.state.request_id = new_id("req")
        response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        return response

    def error(request, status, code, message):
        body = ApiError(code=code, message=message, request_id=request.state.request_id)
        return JSONResponse(body.model_dump(), status_code=status)

    @app.exception_handler(ApiProblem)
    async def problem(request, exc):
        return error(request, exc.status, exc.code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def invalid(request, exc):
        return error(request, 422, "VALIDATION_ERROR", "Confira os campos enviados.")

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        return error(
            request,
            exc.status_code,
            "NOT_FOUND" if exc.status_code == 404 else "VALIDATION_ERROR",
            "Requisição inválida. Confira a rota e os campos.",
        )

    @app.get("/health")
    async def health():
        try:
            async with db.connection() as conn:
                await conn.execute("SELECT id FROM classrooms LIMIT 1")
            database = "ok"
        except Exception:
            database = "error"
        ok = database == "ok"
        return JSONResponse(
            {
                "schema_version": "1.0",
                "status": "ok" if ok else "error",
                "checks": {
                    "database": database,
                    "spacy_model": "regex_only",
                    "privacy_gate_ready": True,
                    "llm_provider": settings.llm_provider,
                    "llm_key_present": False,
                },
                "version": "1.0.0",
                "uptime_s": monotonic() - app.state.started,
            },
            status_code=200 if ok else 503,
        )

    def list_endpoint(table):
        from fastapi import Query

        async def listing(
            limit: int = Query(50, ge=1, le=100),
            offset: int = Query(0, ge=0),
            classroom_id: str | None = None,
        ):
            cond = [] if table == "classrooms" else ["deleted_at IS NULL"]
            args = []
            if table == "students" and classroom_id:
                cond.append(
                    "(json_extract(body,'$.classroom_id') IS NULL OR json_extract(body,'$.classroom_id')=?)"
                )
                args.append(classroom_id)
            where = " WHERE " + " AND ".join(cond) if cond else ""
            async with db.connection() as conn:
                rows = await conn.execute_fetchall(
                    f"SELECT body FROM {table}{where} ORDER BY rowid LIMIT ? OFFSET ?",
                    (*args, limit, offset),
                )
                count = await conn.execute_fetchall(
                    f"SELECT count(*) FROM {table}{where}", args
                )
            return {
                "schema_version": "1.0",
                "items": [json.loads(r[0]) for r in rows],
                "total": count[0][0],
                "limit": limit,
                "offset": offset,
            }

        return listing

    from app.api.classrooms import router as classrooms

    app.include_router(classrooms)
    from app.api.students import router as students

    app.include_router(students)
    from app.api.lessons import router as lessons

    app.include_router(lessons)
    from app.api.simulations import router as simulations

    app.include_router(simulations)
    for table in ("students", "lessons"):
        app.add_api_route(
            f"/api/{table}", list_endpoint(table), methods=["GET"], name=f"list_{table}"
        )
    return app


app = create_app()
