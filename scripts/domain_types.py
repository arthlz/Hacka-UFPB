"""Espelha os tipos de saída Pydantic em TypeScript, sem dependência Node."""

import inspect
import json
from enum import Enum
from pathlib import Path

from app.schemas import (
    auth,
    classroom,
    common,
    lesson,
    planning,
    post_lesson,
    privacy,
    room,
    simulation,
    student,
)
from app.schemas.base import BaseModel


def ts_type(node):
    if "$ref" in node:
        return node["$ref"].split("/")[-1]
    if "anyOf" in node:
        return " | ".join(ts_type(item) for item in node["anyOf"])
    if "enum" in node:
        return " | ".join(map(json.dumps, node["enum"]))
    if "const" in node:
        return json.dumps(node["const"])
    if "prefixItems" in node:
        return "[" + ", ".join(map(ts_type, node["prefixItems"])) + "]"
    if node.get("type") == "array":
        return f"Array<{ts_type(node['items'])}>"
    if node.get("type") == "object":
        value = node.get("additionalProperties", {})
        return f"Record<string, {ts_type(value) if isinstance(value, dict) else 'unknown'}>"
    return {
        "string": "string",
        "integer": "number",
        "number": "number",
        "boolean": "boolean",
        "null": "null",
    }.get(node.get("type"), "unknown")


def render():
    lines = [
        "// Gerado por scripts/domain_types.py a partir dos contratos Pydantic.",
        "",
    ]
    for module in (
        auth,
        common,
        classroom,
        lesson,
        privacy,
        student,
        simulation,
        planning,
        post_lesson,
        room,
    ):
        for name, cls in vars(module).items():
            if not inspect.isclass(cls) or cls.__module__ != module.__name__:
                continue
            if issubclass(cls, Enum):
                lines.append(
                    f"export type {name} = "
                    + " | ".join(json.dumps(e.value) for e in cls)
                    + ";"
                )
            elif issubclass(cls, BaseModel):
                lines.append(f"export interface {name} {{")
                for key, node in cls.model_json_schema()["properties"].items():
                    lines.append(f"  {key}: {ts_type(node)};")
                lines.append("}")
            lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    path = Path(__file__).resolve().parents[1] / "frontend/src/types/domain.ts"
    path.write_text(render())
