"""Logs JSON com correlação e redaction; nenhum conteúdo pedagógico cru."""

import json
import logging
import sys
from datetime import datetime, timezone

SENSITIVE_KEYS = {
    "teacher_observations",
    "observations",
    "sanitized_text",
    "masked_text",
    "pages",
    "pages_json",
    "judge_output",
    "judge_output_json",
    "parallel_feedback",
    "token_map",
    "token_map_hash",
    "filename",
    "original_filename",
    "authorization",
    "headers",
    "body",
    "multipart",
    "student",
    "students",
    "lesson",
    "classroom",
    "privacy",
    "exam_file",
    "content",
    "text",
    "conteudo_base",
    "descricao_turma",
    "dinamica_sala",
    "observacao_professor",
    "rascunho",
    "juiz",
    "documento_slides",
    "replicas",
    "pareceres",
}

MAX_STRING = 512


def _contains_canary(value: str) -> bool:
    # Import tardio evita ciclo entre logging e o pipeline de privacidade.
    from app.privacy_gate.anonymizer import sentinels

    folded = value.casefold()
    return any(word in folded for word in sentinels())


def redact(value, key=None):
    if isinstance(key, str) and key.casefold() in SENSITIVE_KEYS:
        return "[REDACTED]"
    if isinstance(value, dict):
        return {item: redact(content, item) for item, content in value.items()}
    if isinstance(value, (list, tuple)):
        return [redact(item) for item in value]
    if isinstance(value, str):
        if _contains_canary(value):
            return "[REDACTED]"
        if len(value) > MAX_STRING:
            return value[:MAX_STRING] + "…"
    return value


def _timestamp() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    )


class JsonFormatter(logging.Formatter):
    def format(self, record):
        fields = getattr(record, "fields", {}) or {}
        payload = {
            "ts": _timestamp(),
            "level": record.levelname.lower(),
            "event": record.getMessage(),
        }
        payload.update(redact(fields))
        return json.dumps(payload, ensure_ascii=False, default=str)


def configure_logging():
    root = logging.getLogger()
    if any(isinstance(handler.formatter, JsonFormatter) for handler in root.handlers):
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())
    root.addHandler(handler)
    root.setLevel(logging.INFO)


def log_event(
    event: str,
    *,
    level: str = "info",
    request_id: str | None = None,
    simulation_id: str | None = None,
    **fields,
):
    logger = logging.getLogger("simulador")
    logger.log(
        getattr(logging, level.upper(), logging.INFO),
        event,
        extra={
            "fields": {
                "request_id": request_id,
                "simulation_id": simulation_id,
                **fields,
            }
        },
    )
