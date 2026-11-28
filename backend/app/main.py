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
from app.api.practice import router as practice
from app.api.rate_limit import RateLimiter
from app.common import ApiProblem, new_id
from app.config import Settings
from app.db.database import Database
from app.db.seed import seed
from app.observability.logging import configure_logging, log_event
from app.observability.metrics import metrics
from app.orquestracao.servico import OrquestracaoJobs
from app.privacy_gate.audio import WhisperTranscriber
from app.schemas.common import ApiError


def create_app(settings=None):
    settings = settings or Settings()
    configure_logging()
    db = Database(settings.database_path)

    @asynccontextmanager
    async def lifespan(app):
        await db.initialize()
        await seed(db)
        app.state.started = monotonic()
        await app.state.jobs.recover()
        await app.state.orquestracao_jobs.recuperar()
        try:
            yield
        finally:
            await app.state.jobs.stop()
            await app.state.orquestracao_jobs.parar()

    app = FastAPI(title="Simulador Agêntico de Sala de Aula", lifespan=lifespan)
    app.state.db, app.state.settings = db, settings
    app.state.provider = MockProvider(settings.mock_latency_ms)
    app.state.transcriber = WhisperTranscriber(settings.transcriber_model)
    app.state.jobs = Jobs(db)
    app.state.orquestracao_jobs = OrquestracaoJobs(db, settings)
    app.state.rate_limiter = RateLimiter()
    app.add_middleware(BodyLimit)
    origins = {settings.frontend_origin}
    parsed = urlparse(settings.frontend_origin)
    origin_regex = None
    if parsed.hostname in {"localhost", "127.0.0.1"}:
        # A demo local pode ser aberta pelos dois nomes de loopback e por
        # qualquer porta: o preview do editor serve a página em outra origem.
        origins |= {
            f"{parsed.scheme}://{host}:{parsed.port or 3000}"
            for host in ("localhost", "127.0.0.1")
        }
        origin_regex = rf"^{parsed.scheme}://(localhost|127\.0\.0\.1)(:\d+)?$"
    app.add_middleware(
        CORSMiddleware,
        allow_origins=sorted(origins),
        allow_origin_regex=origin_regex,
        allow_methods=["GET", "POST", "DELETE", "PUT"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_id(request: Request, call_next):
        request.state.request_id = new_id("req")
        begin = monotonic()
        client = request.client.host if request.client else "local"
        upload = request.headers.get("content-type", "").startswith(
            "multipart/form-data"
        )
        allowed = request.app.state.rate_limiter.allow(
            f"{client}:all", settings.rate_limit_per_min
        )
        if allowed and upload:
            allowed = request.app.state.rate_limiter.allow(
                f"{client}:upload", settings.upload_rate_limit_per_min
            )
        if not allowed:
            response = error(
                request,
                429,
                "RATE_LIMITED",
                "Muitas requisições. Aguarde um minuto e tente novamente.",
            )
        else:
            response = await call_next(request)
        response.headers["X-Request-ID"] = request.state.request_id
        parts = request.url.path.split("/")
        simulation_id = (
            parts[3]
            if len(parts) > 3
            and parts[1] == "api"
            and parts[2] == "simulations"
            and parts[3].startswith("sim_")
            else None
        )
        log_event(
            "http.request",
            request_id=request.state.request_id,
            simulation_id=simulation_id,
            method=request.method,
            path=request.url.path,
            status=response.status_code,
            duration_ms=round((monotonic() - begin) * 1000, 3),
            upload=upload,
        )
        return response

    def error(request, status, code, message):
        body = ApiError(code=code, message=message, request_id=request.state.request_id)
        return JSONResponse(body.model_dump(), status_code=status)

    @app.exception_handler(ApiProblem)
    async def problem(request, exc):
        if request.headers.get("content-type", "").startswith(
            "multipart/form-data"
        ) and exc.code in {
            "PAYLOAD_TOO_LARGE",
            "UNSUPPORTED_MEDIA_TYPE",
            "LESSON_TOO_MANY_PAGES",
            "PRIVACY_GATE_FAILED",
        }:
            metrics.inc("upload_rejected_total", {"reason": exc.code})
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
                    "llm_key_present": bool(settings.llm_api_key),
                    "transcriber": app.state.transcriber.name
                    if app.state.transcriber.available
                    else "not_installed",
                },
                "version": "1.0.0",
                "uptime_s": monotonic() - app.state.started,
            },
            status_code=200 if ok else 503,
        )

    @app.get("/metrics")
    async def get_metrics():
        return JSONResponse(metrics.snapshot())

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

    from app.api.auth import router as auth

    app.include_router(auth)
    from app.api.classrooms import router as classrooms

    app.include_router(classrooms)
    from app.api.students import router as students

    app.include_router(students)
    from app.api.lessons import router as lessons

    app.include_router(lessons)
    from app.api.simulations import router as simulations

    app.include_router(simulations)
    from app.api.planning import router as planning

    app.include_router(planning)
    from app.api.post_lesson import router as post_lesson

    app.include_router(post_lesson)
    app.include_router(practice)
    from app.api.orquestracao import router as orquestracao

    app.include_router(orquestracao)
    for table in ("students", "lessons"):
        app.add_api_route(
            f"/api/{table}", list_endpoint(table), methods=["GET"], name=f"list_{table}"
        )
    return app


app = create_app()
