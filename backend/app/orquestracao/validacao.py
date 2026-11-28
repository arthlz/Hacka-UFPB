"""Validações determinísticas: trechos literais, recursos disponíveis e tempo de atendimento."""

import re
import unicodedata

from .schemas import Restricoes

_TRACOS = str.maketrans({"−": "-", "–": "-", "—": " ", "×": "*", "÷": "/"})


def sem_acento(texto: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKD", texto) if not unicodedata.combining(c)
    )


def normalizar(texto: str) -> str:
    texto = sem_acento(texto.translate(_TRACOS)).casefold()
    texto = " ".join(re.sub(r"[^\w=+\-*/^()]+", " ", texto).split())
    return re.sub(r" ?([=+\-*/^()]) ?", r"\1", texto)


def contem(texto: str, trecho: str) -> bool:
    alvo = normalizar(trecho)
    return bool(alvo) and alvo in normalizar(texto)


PROIBIDOS = {
    "projetor": r"projetor|projet[ae]\w*|datashow|slides?\b",
    "internet": r"internet|on-?line|youtube|kahoot|google|wi-?fi",
    "celulares_alunos": r"celular(?:es)?|smartphones?",
    "tablets": r"tablets?",
    "copias_impressas": r"impress[oa]s?\b|xerox|fotoc[oó]pias?|xerocad\w*",
    "caixa_som": r"caixa de som",
    "computador_professor": r"computador|notebook",
}
_NEGACAO = re.compile(
    r"(?:\bsem|\bnão|\bnao|\bnem|\bnenhum\w*|\bevit\w*|\bvetad\w*|\bproibid\w*|\bem vez d\w*|"
    r"\bno lugar d\w*|\bsubstitu\w*|\bdispens\w*|\bdescart\w*)\W+(?:[\w-]+\W+){0,3}$",
    re.IGNORECASE,
)
_INDIVIDUAL = re.compile(
    r"(?:atendimento|acompanhamento|explica\w*|tutoria)\s+individua\w*[^.;]{0,60}?(\d+)\s*min",
    re.IGNORECASE,
)


def violacoes(texto: str, restricoes: Restricoes) -> list[str]:
    achados = []
    for recurso, padrao in PROIBIDOS.items():
        if recurso in restricoes.recursos:
            continue
        for m in re.finditer(padrao, texto, re.IGNORECASE):
            if not _NEGACAO.search(texto[max(0, m.start() - 50) : m.start()]):
                achados.append(
                    f"'{m.group(0)}' depende do recurso '{recurso}', que não está disponível"
                )
                break
    if not restricoes.mediador and restricoes.total_alunos >= 25:
        for m in _INDIVIDUAL.finditer(texto):
            if int(m.group(1)) > 2:
                achados.append(
                    f"'{m.group(0)[:70]}' é atendimento individual longo sem mediador"
                )
    return achados
