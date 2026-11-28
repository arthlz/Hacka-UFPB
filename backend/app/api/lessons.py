from hashlib import sha256
from time import perf_counter

from fastapi import APIRouter, File, Form, Request, UploadFile
from starlette.concurrency import run_in_threadpool

from app.common import ApiProblem, new_id, now
from app.api.storage import require
from app.db.seed import lesson_page
from app.privacy_gate.alias_registry import SessionAliasRegistry
from app.privacy_gate.anonymizer import scrub
from app.privacy_gate.pdf_extractor import extract
from app.privacy_gate.service import file_bytes, save_audit
from app.schemas.lesson import LessonDocument

router = APIRouter(prefix="/api/lessons")


@router.post("/upload", status_code=201)
async def upload(
    request: Request, file: UploadFile = File(...), reviewed: bool = Form(False)
):
    data = await file_bytes(file)
    start = perf_counter()
    raw = await run_in_threadpool(extract, data)
    extract_ms = (perf_counter() - start) * 1000
    if any(not p.text for p in raw):
        raise ApiProblem(
            422,
            "PRIVACY_GATE_FAILED",
            "Envie um PDF com texto selecionável em cada página.",
        )
    registry = SessionAliasRegistry(scope="lesson")
    # O separador mantém os offsets globais do preview e os limites entre páginas.
    texts = [p.text.replace("\f", " ") for p in raw]
    audit = scrub("\f".join(texts), registry)
    audit.latency_breakdown["extract"] = extract_ms
    audit.latency_ms += extract_ms
    pages = [
        lesson_page(i, t, "pymupdf", p.has_images)
        for i, (p, t) in enumerate(
            zip(raw, audit.sanitized_text.split("\f"), strict=True), 1
        )
    ]
    lesson = LessonDocument(
        id=new_id("les"),
        filename="les_" + sha256(data).hexdigest()[:8] + ".pdf",
        pages=pages,
        total_pages=len(pages),
        anonymization_audit_id=audit.audit_id,
        created_at=now(),
    )
    async with request.app.state.db.connection() as conn:
        await save_audit(conn, audit, "lesson")
        await conn.execute(
            "INSERT INTO lessons(id,body) VALUES(?,?)",
            (lesson.id, lesson.model_dump_json()),
        )
        if reviewed:
            await conn.execute("INSERT INTO lesson_reviews VALUES(?)", (lesson.id,))
    return {"schema_version": "1.0", "lesson": lesson, "privacy": audit}


@router.delete("/{lesson_id}")
async def delete_lesson(request: Request, lesson_id: str):
    async with request.app.state.db.connection() as conn:
        await require(conn, "lessons", lesson_id)
        await conn.execute(
            "UPDATE lessons SET deleted_at=? WHERE id=?", (now(), lesson_id)
        )
    return {"schema_version": "1.0", "deleted": True}
