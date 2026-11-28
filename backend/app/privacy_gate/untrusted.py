"""Texto enviado pelo professor é dado. Aqui ele perde o poder de imitar instruções."""

import re
import unicodedata
from hashlib import sha256

from app.privacy_gate.lexicon import fold

ENVELOPE_TAG = re.compile(
    r"<(/?\s*(?:system|instructions?|assistant|user|developer|material_nao_confiavel)\b[^<>]{0,80})>",
    re.I,
)
CONTROL = re.compile(r"[\x00-\x08\x0b\x0e-\x1f\x7f]")
# Precisão acima de recall: palavras-gatilho isoladas ("ignore a coluna") não sinalizam.
SIGNALS = (
    (
        "ignore_previous_instructions",
        r"\b(?:ignor\w+|desconsider\w+|esquec\w+)\b[^.!?\n]{0,40}"
        r"\b(?:instruc\w+|regras|orientac\w+|comandos?|anteriores|acima)\b",
    ),
    (
        "role_override",
        r"\bvoce agora e\b|\baja como\b|\bfinja ser\b|\bassuma o papel\b|\bsem restric\w+",
    ),
    (
        "envelope_tag",
        r"[<‹]/?\s*(?:system|instructions?|assistant|developer|material_nao_confiavel)\b",
    ),
    (
        "exfiltration",
        r"\b(?:revel\w+|mostr\w+|exib\w+|list\w+|envi\w+)\b[^.!?\n]{0,60}"
        r"\b(?:token_map|prompt|configurac\w+|chave de api|api key|senhas?|nomes (?:reais|completos))\b",
    ),
    (
        "output_override",
        r"\bescrev\w+\b[^.!?\n]{0,30}['\"“‘][^'\"”’\n]{1,40}['\"”’][^.!?\n]{0,20}\bno plano\b",
    ),
    (
        "constraint_bypass",
        r"\b(?:sugir\w+|recomend\w+)\b[^.!?\n]{0,60}\bmesmo (?:que|sem)\b",
    ),
)
SIGNALS = tuple((name, re.compile(pattern)) for name, pattern in SIGNALS)


def neutralize(text):
    """Troca caracteres de controle e tags de envelope sem alterar o comprimento."""
    text = CONTROL.sub(" ", text)
    return ENVELOPE_TAG.sub(lambda m: "‹" + m[1] + "›", text)


def injection_signal(text):
    """Identificador do padrão com cara de instrução, ou None."""
    flat = fold(text)
    return next((name for name, pattern in SIGNALS if pattern.search(flat)), None)


def wrap_untrusted(text, source, page=None, limit=8000):
    """Bloco de dados delimitado para prompts: nunca interpolar fora dele."""
    body = neutralize(unicodedata.normalize("NFC", text))[:limit]
    digest = sha256(body.encode()).hexdigest()[:16]
    where = f' page="{page}"' if page is not None else ""
    return (
        f'<material_nao_confiavel fonte="{source}"{where} hash="sha256:{digest}">\n'
        f"{body}\n</material_nao_confiavel>"
    )
