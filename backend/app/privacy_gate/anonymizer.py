import re
import unicodedata
from collections import Counter
from functools import lru_cache
from time import perf_counter

from app.common import ApiProblem, new_id
from app.db.seed import load_fixture
from app.schemas.privacy import AnonymizationResult, PiiEntityMatch

WORD = r"[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]+"
NAME = rf"{WORD}(?:[ \t]+(?:(?:d[aeo]s?)[ \t]+)?{WORD})+"
PEER = re.compile(rf"(?i:\bcolega)[ \t]*:?[ \t]+(?P<pii>{NAME}|{WORD})\b")
ALLOW = {
    "são paulo",
    "rio de janeiro",
    "mato grosso",
    "espírito santo",
    "rio grande do sul",
    "teorema de pitágoras",
    "fórmula de bhaskara",
}
TOKENS = {
    "CPF": "[CPF_REMOVIDO]",
    "PHONE": "[CONTATO_REMOVIDO]",
    "EMAIL": "[CONTATO_REMOVIDO]",
    "SCHOOL_ID": "[MATRICULA_REMOVIDA]",
    "ADDRESS": "[ENDERECO_REMOVIDO]",
    "DATE_OF_BIRTH": "[DATA_NASCIMENTO]",
}
PATTERNS = [
    ("EMAIL", re.compile(r"(?i)\b[\w.%+-]+@[\w.-]+\.[a-z]{2,}\b")),
    ("CPF", re.compile(r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}-?\d{2}(?!\d)")),
    (
        "PHONE",
        re.compile(
            r"(?<!\d)(?:\+55[ -]?)?(?:\(\d{2}\)|\d{2})[ \t.-]?\d{4,5}[- .]?\d{4}(?!\d)"
        ),
    ),
    (
        "SCHOOL_ID",
        re.compile(r"(?i)\b(?:matr[ií]cula|RA|RM)[ \t:#-]+(?P<pii>[\w-]*\d[\w-]*)"),
    ),
    ("SCHOOL_ID", re.compile(r"\b20\d\d-\d{3,9}\b")),
    ("DATE_OF_BIRTH", re.compile(r"\b\d{1,2}[/.-]\d{1,2}[/.-](?:19|20)\d\d\b")),
    (
        "ADDRESS",
        re.compile(
            r"(?i)\b(?:rua|avenida|travessa|alameda|av\.)[ \t]+[^,;\n\f|]{1,75},[ \t]*\d+\w*"
        ),
    ),
    (
        "ORG",
        re.compile(
            r"(?i)(?:\b(?:escola|colégio|colegio)\b|\bE\.\s*E\.)[ \t:]+[^,\n\f;|]{1,100}"
        ),
    ),
    (
        "PERSON",
        re.compile(
            r"(?i)\b(?P<label>alun[oa]|nome|estudante|responsável|mãe|pai|prof(?:essor[a]?)?\.?)[ \t]*:[ \t]*(?P<pii>[^\d,:|;\n\f—]{1,100})"
        ),
    ),
    ("PERSON", PEER),
    ("PERSON", re.compile(rf"\b{NAME}\b")),
]


def valid_cpf(value):
    digits = [int(c) for c in value if c.isdigit()]
    if len(digits) != 11 or len(set(digits)) == 1:
        return False
    for length in (9, 10):
        check = (
            sum(d * (length + 1 - i) for i, d in enumerate(digits[:length]))
            * 10
            % 11
            % 10
        )
        if digits[length] != check:
            return False
    return True


@lru_cache
def sentinels():
    data = load_fixture("pii_canaries.json")
    return tuple(
        word.casefold()
        for values in data.values()
        if isinstance(values, list)
        for word in values
    )


def ensure_safe(value):
    folded = unicodedata.normalize("NFC", value).casefold()
    if any(word in folded for word in sentinels()):
        raise ApiProblem(
            422,
            "PRIVACY_GATE_FAILED",
            "Revise os identificadores e envie o texto novamente.",
        )


def masked_preview(kind, raw):
    """Máscara exibível: nomes preservam no máximo duas letras por palavra."""
    if kind != "PERSON":
        return "***"
    words = []
    for word in raw.split():
        words.append(word[:2] + "***" if len(word) > 2 else "***")
    return " ".join(words)


def person_alias(match, text, raw, registry):
    label = match.groupdict().get("label", "").casefold()
    if label.startswith("prof"):
        return registry.assign(raw, "teacher")
    if match.re is PEER or label in {"responsável", "mãe", "pai"}:
        return registry.assign(raw, "peer")
    if label:
        # Um rótulo no meio de uma frase pode identificar outra pessoa.
        prefix = text[:match.start()].rstrip(" \t")
        if prefix and prefix[-1] not in "\n\f;|":
            return registry.assign(raw, "peer")
    return registry.assign(raw, "student", student_field=bool(label))


def scrub(text, registry):
    start = perf_counter()
    spans = []

    def add(a, b, kind, token, detector, confidence):
        if any(a < end and begin < b for begin, end, *_ in spans):
            return
        spans.append((a, b, kind, token, detector, confidence))

    for kind, pattern in PATTERNS:
        for match in pattern.finditer(text):
            a, b = match.span("pii" if "pii" in match.groupdict() else 0)
            raw = text[a:b].rstrip()
            b = a + len(raw)
            if not raw or (kind == "PERSON" and raw.casefold() in ALLOW):
                continue
            if any(a < end and begin < b for begin, end, *_ in spans):
                continue
            confidence = 0.99
            detector = "regex"
            token = TOKENS.get(kind)
            if kind == "CPF" and not valid_cpf(raw):
                # Identificadores formatados ou rotulados continuam confidenciais.
                if raw.isdigit() and not re.search(
                    r"(?i)cpf[\s:]*$", text[max(0, a - 12) : a]
                ):
                    continue
                confidence = 0.8
            if kind in ("ORG", "PERSON"):
                detector = "context_rule"
                token = registry.assign(raw, "org") if kind == "ORG" else person_alias(match, text, raw, registry)
                confidence = 0.85
            add(a, b, kind, token, detector, confidence)
    for first, token in registry.mentions():
        for match in re.finditer(r"(?i)\b" + re.escape(first) + r"\b", text):
            add(*match.span(), "PERSON", token, "context_rule", 0.8)

    parts, masked_parts, matches, previous, pos = [], [], [], 0, 0
    for a, b, kind, token, detector, confidence in sorted(spans):
        raw = text[a:b]
        preview = masked_preview(kind, raw)
        parts.append(text[previous:a])
        masked_parts.append(text[previous:a])
        pos += a - previous
        parts.append(token)
        masked_parts.append(preview)
        matches.append(
            PiiEntityMatch(
                entity_type=kind,
                detector=detector,
                confidence=confidence,
                original_span=(a, b),
                sanitized_span=(pos, pos + len(token)),
                masked_preview=preview,
                replacement_token=token,
            )
        )
        pos += len(token)
        previous = b
    sanitized = "".join(parts) + text[previous:]
    masked_text = "".join(masked_parts) + text[previous:]
    ensure_safe(sanitized)
    ensure_safe(masked_text)
    elapsed = (perf_counter() - start) * 1000
    return AnonymizationResult(
        audit_id=new_id("aud"),
        mode="fast_regex",
        sanitized_text=sanitized,
        masked_text=masked_text,
        entities_removed=matches,
        entity_counts=dict(Counter(e.entity_type for e in matches)),
        token_map_hash=registry.hash_map(),
        latency_ms=elapsed,
        latency_breakdown={"extract": 0, "regex": elapsed, "ner": 0},
        residual_risk_notes=[
            "Regras locais sem NER. Revise nomes e identificadores indiretos."
        ],
        requires_human_review=True,
    )
