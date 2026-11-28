"""Pseudonimização local por regras: identificadores, pistas de contexto e léxico de nomes."""

import re
import unicodedata
from collections import Counter
from functools import lru_cache
from time import perf_counter

from app.common import ApiProblem, new_id
from app.db.seed import load_fixture
from app.privacy_gate.alias_registry import FIXED
from app.privacy_gate.lexicon import (
    ALLOW,
    AMBIGUOUS,
    COMMON,
    GIVEN,
    PARTICLES,
    SURNAMES,
    fold,
)
from app.privacy_gate.untrusted import neutralize
from app.schemas.privacy import AnonymizationResult, PiiEntityMatch

WORD = r"[A-ZÀ-ÖØ-Þ][a-zà-öø-ÿ]+"
NAME = rf"{WORD}(?:[ \t]+(?:(?:d[aeo]s?)[ \t]+)?{WORD})+"
CAP = r"[A-ZÀ-ÖØ-Þ][\w.'’-]*"
LETTER = "A-Za-zÀ-ÖØ-öø-ÿ"
TOKEN = re.compile(rf"[{LETTER}]+(?:['’-][{LETTER}]+)*")
GAP = re.compile(r"[ \t]+")
GENERIC = re.compile(rf"\b{NAME}\b")
ALLOWED = re.compile(r"\b(?:" + "|".join(map(re.escape, ALLOW)) + r")\b")
MONTH = (
    "(?:janeiro|fevereiro|mar[çc]o|abril|maio|junho|julho|agosto|setembro"
    "|outubro|novembro|dezembro)"
)
DATE_NUM = r"\d{1,2}[/.-]\d{1,2}[/.-](?:\d{4}|\d{2})"
DATE_TEXT = rf"\d{{1,2}}º?[ \t]+de[ \t]+{MONTH}[ \t]+de[ \t]+\d{{4}}"
ORG_KEY = (
    "(?:Escola|ESCOLA|Colégio|COLÉGIO|Colegio|COLEGIO|Instituto|INSTITUTO|Creche"
    r"|CRECHE|EREM|EMEF|EMEI|EEEFM|EEEF|ECIT|ECI|ETE|CEI|E\.[ \t]*E\.|E\.[ \t]*M\.)"
)
TOKENS = {
    "CPF": "[CPF_REMOVIDO]",
    "PHONE": "[CONTATO_REMOVIDO]",
    "EMAIL": "[CONTATO_REMOVIDO]",
    "SCHOOL_ID": "[MATRICULA_REMOVIDA]",
    "ADDRESS": "[ENDERECO_REMOVIDO]",
    "DATE_OF_BIRTH": "[DATA_NASCIMENTO]",
    "OTHER": "[ID_REMOVIDO]",
}
# Tokens que o próprio scrub emite. Texto já pseudonimizado volta sem ser alterado.
EMITTED = re.compile(
    r"\[(?:ALUNO_[A-Z]+|PESSOA(?:_\d+)?|INSTITUICAO_\d+)\]|"
    + "|".join(map(re.escape, sorted({*TOKENS.values(), *FIXED.values()})))
)
BOTH = ("student", "lesson")
STUDENT = ("student",)
# Ordem de precedência: identificadores determinísticos vencem regras de contexto.
PATTERNS = [
    ("EMAIL", re.compile(r"(?i)\b[\w.%+-]+@[\w.-]+\.[a-z]{2,}\b"), BOTH),
    ("CPF", re.compile(r"(?<!\d)\d{3}\.?\d{3}\.?\d{3}[-/]?\d{2}(?!\d)"), BOTH),
    (
        "CPF",
        re.compile(r"(?i)\bcpf\b[ \t:nº°.#-]{0,6}(?P<pii>\d[\d .\-/]{9,16}\d)"),
        BOTH,
    ),
    (
        "PHONE",
        re.compile(
            r"(?<!\d)(?:\+55[ -]?)?(?:\(\d{2}\)|\d{2})[ \t.-]?\d{4,5}[- .]?\d{4}(?!\d)"
        ),
        BOTH,
    ),
    (
        "PHONE",
        re.compile(
            r"(?i)\b(?:tel(?:efone)?|cel(?:ular)?|whats(?:app)?|zap|fone|contato|recado)\b"
            r"[^\n\f\d]{0,20}(?P<pii>(?:9[ .]?)?\d{4}[- .]?\d{4})(?!\d)"
        ),
        BOTH,
    ),
    ("PHONE", re.compile(r"(?<![\d-])9[ .]?\d{4}-\d{4}(?![\d-])"), STUDENT),
    (
        "SCHOOL_ID",
        re.compile(
            r"(?i)\b(?:matr[ií]cula|RA|RM)\b[ \t:#.-]*(?:n[ºo°.]{0,2}[ \t]*)?"
            r"(?P<pii>[\w-]*\d[\w-]*)"
        ),
        BOTH,
    ),
    # O segundo bloco não pode ser um ano: "2026-2027" é intervalo, não matrícula.
    ("SCHOOL_ID", re.compile(r"\b20\d\d-(?!(?:19|20)\d\d\b)\d{3,9}\b"), BOTH),
    (
        "OTHER",
        re.compile(
            r"(?i)\b(?:RG|CRM|CRP|CNS|NIS|PIS|CNH|identidade|cart[ãa]o[ \t]+(?:do[ \t]+)?sus|sus)\b"
            r"[ \t:#.nº°-]{0,8}(?P<pii>\d[\d .\-/]{3,24}[\dxX])"
        ),
        BOTH,
    ),
    (
        "DATE_OF_BIRTH",
        re.compile(
            r"(?i)\b(?:DN|nasc(?:imento|id[oa])?\.?|data[ \t]+de[ \t]+nasc\w*)[ \t:.-]*"
            rf"(?:em[ \t]+)?(?P<pii>{DATE_NUM}|{DATE_TEXT})"
        ),
        BOTH,
    ),
    # Datas de calendário só são tratadas como pessoais no material do aluno.
    (
        "DATE_OF_BIRTH",
        re.compile(r"\b\d{1,2}[/.-]\d{1,2}[/.-](?:19|20)\d\d\b"),
        STUDENT,
    ),
    ("DATE_OF_BIRTH", re.compile(rf"(?i)\b{DATE_TEXT}"), STUDENT),
    (
        "ADDRESS",
        re.compile(
            r"(?i)\b(?:rua|avenida|travessa|alameda|av\.)[ \t]+[^,;\n\f|]{1,75},[ \t]*\d+\w*"
        ),
        STUDENT,
    ),
    (
        "ADDRESS",
        re.compile(
            r"\b(?:Rua|R\.|Avenida|Av\.?|Travessa|Tv\.|Alameda|Praça|Rodovia|Estrada)[ \t]+"
            rf"(?:d[aeo]s?[ \t]+)?{CAP}(?:[ \t]+(?:d[aeo]s?[ \t]+)?{CAP}){{0,5}}"
            r",?[ \t]*(?:n[ºo°.]{0,2}[ \t]*)?\d+\w*"
        ),
        BOTH,
    ),
    (
        "ADDRESS",
        re.compile(
            rf"(?i:\bbairro)[ \t]+(?:d[aeo]s?[ \t]+)?{CAP}(?:[ \t]+(?:d[aeo]s?[ \t]+)?{CAP}){{0,3}}"
        ),
        BOTH,
    ),
    ("ADDRESS", re.compile(r"\b\d{5}-\d{3}\b"), STUDENT),
    # A instituição precisa de nome próprio: "na escola ele se distrai" permanece.
    (
        "ORG",
        re.compile(
            rf"\b{ORG_KEY}(?:[ \t:]+(?:(?:de|do|da|dos|das|e|em)[ \t]+)*{CAP})+"
        ),
        BOTH,
    ),
    (
        "ORG",
        re.compile(
            r"(?i:\b(?:escola|col[ée]gio)[ \t]+(?:estadual|municipal|t[ée]cnica|particular)\b)"
            r"[^,\n\f;|.]{1,80}"
        ),
        BOTH,
    ),
]
LABELLED = re.compile(
    r"(?i)\b(?P<label>nome(?:[ \t]+(?:completo|d[oa][ \t]+(?:alun[oa]|estudante)))?"
    r"|alun[oa]|estudante|respons[áa]vel|m[ãa]e|pai|prof(?:essor[a]?)?\.?)"
    r"[ \t]*:[ \t]*(?P<pii>[^\d,:|;\n\f—]{1,100})"
)
CUES = (
    ("teacher", r"prof(?:essor[a]?|ª|a)?\.?|docente|diretor[a]?|coordenador[a]?"),
    (
        "professional",
        r"dr[a]?\.?|doutor[a]?|psic[óo]log[oa]|fonoaudi[óo]log[oa]|psicopedagog[oa]"
        r"|neuropediatra|pediatra|terapeuta|m[ée]dic[oa]",
    ),
    (
        "guardian",
        r"dona|sr[a]?\.?|senhor[a]?|m[ãa]e|pai|av[óôo]|ti[oa]|respons[áa]vel|irm[ãa]o?"
        r"|madrasta|padrasto",
    ),
    ("peer", r"colegas?|amig[oa]s?|prim[oa]"),
    ("student", r"alun[oa]|estudante|menin[oa]|garot[oa]|crian[çc]a|adolescente"),
)
CUE = re.compile(
    r"(?i)\b(?:"
    + "|".join(f"(?P<{role}>{pattern})" for role, pattern in CUES)
    + r")(?![\w])(?:[ \t]+(?:dele|dela|d[oa][ \t]+(?:alun[oa]|estudante)))?[ \t]*[:,]?[ \t]+"
)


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


def name_run(text, pos, limit=None):
    """Fim da sequência com cara de nome iniciada em pos; devolve pos se não houver."""
    limit = len(text) if limit is None else limit
    end, cursor = pos, pos
    for _ in range(8):
        match = TOKEN.match(text, cursor, limit)
        if not match:
            break
        word, key = match[0], fold(match[0])
        if key in PARTICLES:
            if end == pos:
                break
        elif key in GIVEN or key in SURNAMES:
            end = match.end()
        elif (
            word[0].isupper()
            and len(word) > 1
            and key not in COMMON
            and not text[match.end() : match.end() + 1].isdigit()
        ):
            end = match.end()
        else:
            break
        gap = GAP.match(text, match.end(), limit)
        if not gap:
            break
        cursor = gap.end()
    return end


def labelled_role(label, text, start):
    key = fold(label)
    if key.startswith("prof"):
        return "teacher", False
    if key in ("responsavel", "mae", "pai"):
        return "guardian", False
    # Um rótulo no meio de uma frase pode identificar outra pessoa.
    line = re.split(r"[\n\f;|]", text[:start])[-1]
    # O travessão separa título e campo, mas não muda o referente da frase.
    if re.search(r"(?i)\b(?:colega|parceir[oa]|outr[oa] alun[oa])\b", line):
        return "peer", False
    if re.search(r"[a-zà-öø-ÿ]{2,}[ \t]*$", line):
        return "peer", False
    return "student", True


def mention_pattern(first):
    stem = re.escape(first[:-1]) if first[-1:] in "aeos" else re.escape(first)
    name = re.escape(first)
    return rf"(?i)\b(?:{name}(?:z?inh[oa]s?)?|{stem}inh[oa]s?)\b"


def scrub(text, registry, scope=None):
    start = perf_counter()
    scope = scope or getattr(registry, "scope", "student")
    # Mesmo comprimento da entrada: os offsets do diff continuam válidos.
    text = neutralize(text)
    spans = []
    # Mesma largura do original para comparar offsets com a allowlist pedagógica.
    flat = "".join((fold(c) or c)[0] for c in text)
    allowed = [m.span() for m in ALLOWED.finditer(flat)]

    def pedagogical(a, b):
        return any(a < end and begin < b for begin, end in allowed)

    kept = [m.span() for m in EMITTED.finditer(text)]

    def free(a, b):
        return not any(a < end and begin < b for begin, end, *_ in (*spans, *kept))

    def add(a, b, kind, token, detector, confidence):
        if a < b and free(a, b):
            spans.append((a, b, kind, token, detector, confidence))

    def person(a, b, role, confidence, *, field=False, cued=False):
        raw = text[a:b]
        if not raw.strip() or not free(a, b):
            return
        if scope == "lesson" and role in ("student", "peer"):
            role = "person"
        # Só menções sem rótulo herdam o pseudônimo de quem já foi registrado.
        token = None if cued else registry.resolve(raw)
        if token is None:
            if role == "student":
                token = registry.assign(raw, role, student_field=field)
            else:
                token = registry.assign(raw, role)
        add(a, b, "PERSON", token, "context_rule", confidence)

    for kind, pattern, scopes in PATTERNS:
        if scope not in scopes:
            continue
        for match in pattern.finditer(text):
            a, b = match.span("pii" if "pii" in match.groupdict() else 0)
            raw = text[a:b].rstrip(" \t.")
            b = a + len(raw)
            if not raw or not free(a, b):
                continue
            confidence, detector, token = 0.99, "regex", TOKENS.get(kind)
            if kind == "CPF" and not valid_cpf(raw):
                # Identificadores formatados ou rotulados continuam confidenciais.
                if raw.isdigit() and not re.search(
                    r"(?i)cpf[\s:]*$", text[max(0, a - 12) : a]
                ):
                    continue
                confidence = 0.8
            if kind == "ORG":
                detector, confidence = "context_rule", 0.85
                token = registry.assign(raw, "org")
            add(a, b, kind, token, detector, confidence)

    for match in LABELLED.finditer(text):
        a, b = match.span("pii")
        b = a + len(text[a:b].rstrip())
        end = name_run(text, a, b)
        if end == a and all(fold(w) in COMMON for w in TOKEN.findall(text[a:b])):
            continue  # campo em branco de formulário
        role, field = labelled_role(match["label"], text, match.start())
        person(a, end if end > a else b, role, 0.9, field=field, cued=True)

    for match in CUE.finditer(text):
        role, a = match.lastgroup, match.end()
        if role != "student" and not text[a : a + 1].isupper():
            continue
        end = name_run(text, a)
        if end > a:
            person(a, end, role, 0.85, cued=True)

    for match in TOKEN.finditer(text):
        key, a = fold(match[0]), match.start()
        if key not in GIVEN or not free(a, match.end()):
            continue
        capital = match[0][0].isupper()
        end = name_run(text, a)
        single = end == match.end()
        # Prenome solto exige maiúscula; prenome que também é palavra comum exige sequência capitalizada.
        if (single and not capital) or (key in AMBIGUOUS and (single or not capital)):
            continue
        if pedagogical(a, end):
            continue
        person(a, end, "student", 0.6 if single else 0.85)

    if scope == "student":
        for match in GENERIC.finditer(text):
            words = TOKEN.findall(match[0])
            if all(fold(w) in COMMON or fold(w) in PARTICLES for w in words):
                continue
            if pedagogical(*match.span()):
                continue
            person(*match.span(), "student", 0.6)

    for first, token in registry.mentions():
        for match in re.finditer(mention_pattern(first), text):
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
    notes = ["Regras locais sem NER. Revise nomes e identificadores indiretos."]
    if any(e.entity_type == "PERSON" and e.confidence <= 0.6 for e in matches):
        notes.append("Nome detectado por heurística de baixa confiança. Confirme na revisão.")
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
        residual_risk_notes=notes,
        requires_human_review=True,
    )
