"""Trilha offline versionada: não alterar os itens de uma versão já atribuída."""

from dataclasses import dataclass

from app.schemas.base import BaseModel


@dataclass(frozen=True)
class Item:
    prompt: str
    options: tuple[str, ...]
    key: int
    hint: str
    example: str


TRACK = "equacoes-v1"
ITEMS = (
    Item(
        "x + 4 = 9. Quanto vale x?",
        ("4", "5", "13"),
        1,
        "Que operação desfaz a soma de 4?",
        "Em y + 2 = 8, subtraia 2 dos dois lados.",
    ),
    Item(
        "3x = 12. Quanto vale x?",
        ("4", "9", "36"),
        0,
        "3x significa três grupos iguais. Como descobrir um grupo?",
        "Em 2y = 10, divida os dois lados por 2.",
    ),
    Item(
        "2x + 3 = 11. Quanto vale x?",
        ("7", "8", "4"),
        2,
        "Desfaça a soma antes de desfazer a multiplicação.",
        "Em 3y + 1 = 10, subtraia 1 dos dois lados. Depois divida ambos por 3.",
    ),
)

SUPPORT = {
    "steps": "1. Leia a igualdade. 2. Encontre o valor. 3. Confira substituindo a letra.",
    "example": "Experimente resolver um exemplo parecido antes de escolher.",
    "read": "Leia x como 'um número'. Procure o valor que torna os dois lados iguais.",
}


def support_for(profile):
    patterns = profile["gap_map"]["error_patterns"]
    first = next((p["barrier_type"] for p in patterns if p["severity"] == "HIGH"), None)
    return {"PREREQUISITE_GAP": "example", "TEXT_COMPREHENSION": "read"}.get(
        first, "steps"
    )


class TutorHint(BaseModel):
    hint: str


def tutor(payload):
    item = ITEMS[payload["item"]]
    parts = [SUPPORT[payload["support"]], item.hint]
    if payload["support"] == "example" or payload["errors"]:
        parts.append(item.example)
    return TutorHint(hint=" ".join(parts))
