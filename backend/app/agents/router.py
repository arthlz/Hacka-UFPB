import asyncio
import json
from time import perf_counter
from typing import Callable, TypeVar

from pydantic import BaseModel

from app.privacy_gate.anonymizer import ensure_safe

T = TypeVar("T", bound=BaseModel)


class MockProvider:
    """Contrato estruturado offline. A fábrica determinística é específica do agente."""

    async def generate(
        self, schema: type[T], payload: dict, factory: Callable[[dict], T]
    ) -> T:
        start = perf_counter()
        # A fronteira de chamada aceita somente dados serializáveis.
        content = json.dumps(payload, ensure_ascii=False)
        ensure_safe(content)
        value = await asyncio.to_thread(factory, json.loads(content))
        ensure_safe(value.model_dump_json())
        result = schema.model_validate_json(value.model_dump_json())
        if "latency_ms" in schema.model_fields:
            result.latency_ms = (perf_counter() - start) * 1000
        return result
