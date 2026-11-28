"""Pseudonimização mínima antes de qualquer modelo (stub do plano, §5.1).

Troca nomes conhecidos pelo pseudônimo e mascara padrões de documento. É o ponto de encaixe de
uma futura camada NER local; o resto do pipeline não muda. O `vazamentos` é a segunda barreira:
o cliente LLM recusa enviar qualquer texto que ainda contenha um nome protegido.
"""

import re
import unicodedata

PADROES = [
    (re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b"), "[CPF_REMOVIDO]"),
    (re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+"), "[EMAIL_REMOVIDO]"),
    (re.compile(r"\(?\b\d{2}\)?\s?9?\d{4}-?\d{4}\b"), "[TELEFONE_REMOVIDO]"),
    (re.compile(r"(?i)\bmatr[íi]cula\s*(?:n[º°o.]*)?\s*[:#-]?\s*[\w./-]*\d[\w./-]*"), "[MATRICULA_REMOVIDA]"),
    (re.compile(r"\b\d{2}/\d{2}/\d{4}\b"), "[DATA_REMOVIDA]"),
]
_VARIANTES = {"a": "aáàâãä", "e": "eéèêë", "i": "iíìîï", "o": "oóòôõö", "u": "uúùûü", "c": "cç", "n": "nñ"}


def sem_acento(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c))


def _regex_nome(nome: str) -> re.Pattern:
    """Casa o nome ignorando caixa e acento (Lucia == Lúcia)."""
    partes = ("[" + _VARIANTES[c] + "]" if c in _VARIANTES else re.escape(c) for c in sem_acento(nome).lower())
    return re.compile(r"(?<!\w)" + "".join(partes) + r"(?!\w)", re.IGNORECASE)


def partes_protegidas(nomes: dict[str, str]) -> list[str]:
    """Nome completo e cada parte com 3+ letras, do mais longo para o mais curto."""
    partes = {p for nome in nomes for p in [nome, *nome.split()] if len(p) >= 3}
    return sorted(partes, key=len, reverse=True)


def pseudonimizar(texto: str, nomes: dict[str, str]) -> str:
    """`nomes` mapeia nome real → pseudônimo (ex.: {"Lucas Ferreira": "ALUNO_01"})."""
    for nome, alias in sorted(nomes.items(), key=lambda kv: len(kv[0]), reverse=True):
        for parte in [nome, *nome.split()]:
            if len(parte) >= 3:
                texto = _regex_nome(parte).sub(alias, texto)
    for padrao, troca in PADROES:
        texto = padrao.sub(troca, texto)
    return neutralizar(texto)


def neutralizar(texto: str) -> str:
    """Texto do professor entra em blocos delimitados; impede que feche ou abra tags."""
    return texto.replace("<", "‹").replace(">", "›")


def vazamentos(texto: str, protegidos: list[str]) -> list[str]:
    return [p for p in protegidos if _regex_nome(p).search(texto)]
