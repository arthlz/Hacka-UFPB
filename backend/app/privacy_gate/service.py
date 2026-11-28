from time import perf_counter

from starlette.concurrency import run_in_threadpool

from app.observability.metrics import metrics
from app.privacy_gate.alias_registry import SessionAliasRegistry
from app.privacy_gate.anonymizer import scrub
from app.privacy_gate.pdf_extractor import MAX_BYTES, extract


async def file_bytes(upload):
    try:
        return await upload.read(MAX_BYTES + 1)
    finally:
        await upload.close()


async def review(observation, data, start=0, student_name=""):
    registry = SessionAliasRegistry(start)
    if student_name.strip():
        # O nome do titular vira o pseudônimo do próprio perfil onde for citado.
        registry.assign(student_name, "student", student_field=True)
    begin = perf_counter()
    raw_pages = (
        await run_in_threadpool(extract, data, allow_image=True)
        if data is not None
        else []
    )
    extract_ms = (perf_counter() - begin) * 1000
    audit = scrub(observation, registry)
    pages = [scrub(page.text, registry) for page in raw_pages]
    if any(not page.text for page in raw_pages):
        audit.residual_risk_notes.append(
            "Imagem descartada. Envie prova em PDF nativo para analisar a correção."
        )
    audit.latency_breakdown["extract"] = extract_ms
    audit.latency_ms = (perf_counter() - begin) * 1000
    audit.token_map_hash = registry.hash_map()
    results = [audit, *pages]
    for result in results:
        metrics.observe(
            "privacy_gate_latency_ms", result.latency_ms, {"mode": result.mode}
        )
        for kind, count in result.entity_counts.items():
            metrics.inc(
                "privacy_entities_removed_total", {"type": kind}, count
            )
        if result.requires_human_review:
            metrics.inc("privacy_human_review_total")
    return registry, audit, pages


async def save_audit(conn, audit, scope):
    body = audit.model_dump(
        exclude={"sanitized_text", "masked_text", "entities_removed"}
    )
    import json

    await conn.execute(
        "INSERT INTO privacy_audits VALUES(?,?)",
        (audit.audit_id, json.dumps(body | {"scope": scope})),
    )
