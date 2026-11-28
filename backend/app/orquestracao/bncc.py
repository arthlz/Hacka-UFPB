"""Sugestão de habilidades da BNCC em linguagem de professor.

O professor não deve precisar abrir o documento da BNCC para preencher código de habilidade.
O catálogo local guarda, por código, o ano, o objeto de conhecimento, o texto oficial e uma
frase de apoio. A sugestão é determinística (sem LLM): cruza ano/série com o assunto digitado.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import TypedDict

from .validacao import sem_acento

BNCC_DIR = Path(__file__).parent / "bncc"

_STOPWORDS = {
    "a",
    "as",
    "o",
    "os",
    "de",
    "da",
    "das",
    "do",
    "dos",
    "e",
    "em",
    "na",
    "nas",
    "no",
    "nos",
    "para",
    "por",
    "com",
    "que",
    "um",
    "uma",
    "ao",
    "aos",
    "se",
    "sobre",
    "entre",
    "como",
}


class HabilidadeBNCC(TypedDict):
    codigo: str
    ano: int
    unidade: str
    objeto: str
    descricao: str
    para_o_professor: str
    palavras_chave: list[str]


def carregar(disciplina: str) -> tuple[str, dict[str, HabilidadeBNCC]]:
    """Devolve (unidade temática, habilidades por código) para a disciplina, se houver catálogo."""
    chave = sem_acento(disciplina).lower().strip()
    arquivo = BNCC_DIR / f"{chave}.json"
    if not arquivo.exists():
        return "", {}
    dados = json.loads(arquivo.read_text(encoding="utf-8"))
    unidade = str(dados.get("unidade_tematica", ""))
    habilidades = {
        codigo: HabilidadeBNCC(
            codigo=codigo,
            ano=int(info.get("ano", 0)),
            unidade=unidade,
            objeto=str(info.get("objeto", "")),
            descricao=str(info.get("descricao", "")),
            para_o_professor=str(info.get("para_o_professor", "")),
            palavras_chave=list(info.get("palavras_chave", [])),
        )
        for codigo, info in dados.get("habilidades", {}).items()
    }
    return unidade, habilidades


def texto_para_prompt(habilidades: dict[str, HabilidadeBNCC]) -> dict[str, str]:
    """Formato enxuto para o prompt: código → texto oficial + objeto de conhecimento."""
    return {
        codigo: f"{h['descricao']} (objeto de conhecimento: {h['objeto']})"
        for codigo, h in habilidades.items()
    }


def ano_da_serie(serie: str) -> int | None:
    m = re.search(r"(\d{1,2})\s*[ºo°]?\s*ano", sem_acento(serie).lower())
    return int(m.group(1)) if m else None


def _tokens(texto: str) -> set[str]:
    bruto = sem_acento(texto).lower().replace("º", "o").replace("°", "o")
    normalizado = re.sub(r"[^a-z0-9\s]", " ", bruto)
    return {
        _stem(t)
        for t in normalizado.split()
        if (len(t) > 2 or t.isdigit() or re.fullmatch(r"\d+[a-z]", t))
        and t not in _STOPWORDS
    }


def _stem(token: str) -> str:
    """Iguala singular e plural (equação/equações, grau/graus) sem dicionário externo."""
    if token.endswith(("oes", "aes")):
        return token[:-3] + "ao"
    if token.endswith(("ais", "eis", "ois")):
        return token[:-3] + {"ais": "al", "eis": "el", "ois": "ol"}[token[-3:]]
    if token.endswith("ns"):
        return token[:-2] + "m"
    if token.endswith("s") and len(token) > 3:
        return token[:-1]
    return token


def _normalizar_frase(texto: str) -> str:
    return re.sub(r"\s+", " ", sem_acento(texto).lower())


def sugerir(
    disciplina: str,
    serie: str,
    assunto: str,
    titulo_base: str = "",
    limite: int = 4,
) -> list[dict]:
    """Ranqueia habilidades do catálogo pelo que o professor digitou. Nunca chama modelo."""
    _, habilidades = carregar(disciplina)
    if not habilidades:
        return []

    ano_serie = ano_da_serie(serie)
    alvo = _normalizar_frase(f"{assunto} {titulo_base}")
    tokens_alvo = _tokens(alvo)
    if not tokens_alvo and ano_serie is None:
        return []

    sugestoes: list[dict] = []
    for codigo, h in habilidades.items():
        casadas = [
            p for p in h["palavras_chave"] if _tokens(p) and _tokens(p) <= tokens_alvo
        ]
        comuns = tokens_alvo & _tokens(h["objeto"])
        comuns_descricao = tokens_alvo & _tokens(h["descricao"])

        topical = (
            min(48, 12 * len(casadas))
            + min(18, 6 * len(comuns))
            + min(9, 3 * len(comuns_descricao))
        )

        # Com assunto digitado, o ano sozinho não basta: sem ligação com o tema, não sugere.
        if tokens_alvo and topical == 0:
            continue

        if ano_serie is not None and h["ano"]:
            distancia = abs(h["ano"] - ano_serie)
            pontos = (
                20 + topical if distancia == 0 else topical - min(30, 10 * distancia)
            )
        else:
            pontos = topical

        if pontos <= 0:
            continue

        sugestoes.append(
            {
                "codigo": codigo,
                "ano": h["ano"],
                "unidade": h["unidade"],
                "objeto": h["objeto"],
                "descricao": h["descricao"],
                "para_o_professor": h["para_o_professor"],
                "motivo": _motivo(h, ano_serie, casadas, comuns),
                "aderencia": max(0, min(100, pontos)),
            }
        )

    sugestoes.sort(key=lambda s: (-s["aderencia"], s["codigo"]))
    if tokens_alvo:
        # Sugestão fraca (outro ano, tema distante) só confunde: fica só o melhor palpite.
        sugestoes = [s for s in sugestoes if s["aderencia"] >= 25] or sugestoes[:1]
    return sugestoes[:limite]


def _motivo(
    h: HabilidadeBNCC, ano_serie: int | None, casadas: list[str], comuns: set[str]
) -> str:
    if h["ano"] and ano_serie is not None and h["ano"] != ano_serie:
        partes = [f"Habilidade do {h['ano']}º ano (o seu é o {ano_serie}º)"]
    elif h["ano"]:
        partes = [f"Habilidade do {h['ano']}º ano"]
    else:
        partes = []

    if casadas:
        partes.append("que trata de " + ", ".join(casadas[:3]))
    elif comuns:
        partes.append(f"que trata de {h['objeto'].lower()}")

    texto = " ".join(partes) or f"Liga-se ao que você digitou em {h['objeto'].lower()}"
    return texto[0].upper() + texto[1:] + "."


def detalhes(disciplina: str, codigos: list[str]) -> list[dict]:
    """Código + explicação em português, para a tela não obrigar o professor a abrir a BNCC."""
    _, habilidades = carregar(disciplina)
    saida = []
    for codigo in codigos:
        h = habilidades.get(codigo)
        if not h:
            continue
        saida.append(
            {
                "codigo": codigo,
                "unidade": h["unidade"],
                "objeto": h["objeto"],
                "para_o_professor": h["para_o_professor"],
            }
        )
    return saida


def desconhecidos(disciplina: str, codigos: list[str]) -> list[str]:
    """Códigos que não existem no catálogo da disciplina (para recusar antes de chamar o modelo)."""
    _, habilidades = carregar(disciplina)
    if not habilidades:
        return []
    return [c for c in codigos if c not in habilidades]
