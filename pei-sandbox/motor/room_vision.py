"""A2 Visão da sala: imagens e/ou descrição → grade, estruturas e posição atual dos alunos marcados."""

from pathlib import Path

from .llm import LLM, bloco, carregar_prompt
from .schemas import LeituraSala, SalaConfig


def _validar(leitura: LeituraSala) -> list[str]:
    g, erros = leitura.grade, []
    ocupantes = [(m.marcador, m.posicao) for m in leitura.marcadores]
    if leitura.ancora:
        ocupantes.append(("âncora", leitura.ancora))
    for nome, p in [*ocupantes, *(("bloqueada", p) for p in leitura.celulas_bloqueadas)]:
        if not g.contem(p):
            erros.append(f"{nome} em {p} está fora da grade {g.cols}x{g.filas} (col 0..{g.cols - 1}, fila 0..{g.filas - 1})")
    posicoes = [p for _, p in ocupantes]
    if len(set(posicoes)) != len(posicoes):
        erros.append("dois ocupantes na mesma carteira")
    rotulos = [m.marcador.strip().upper() for m in leitura.marcadores]
    if len(set(rotulos)) != len(rotulos):
        erros.append("marcador repetido")
    return erros


async def ler_sala(llm: LLM, imagens: list[Path], descricao: str) -> LeituraSala:
    usuario = bloco("descricao_professor", descricao or "(sem descrição)") + f"\nImagens anexadas: {len(imagens)}."
    return await llm.gerar(
        LeituraSala,
        papel="visao",
        sistema=carregar_prompt("visao_sala"),
        usuario=usuario,
        modelo=llm.cfg.vision_model if imagens else llm.cfg.fast_model,
        imagens=imagens,
        temperatura=0.0,
        max_tokens=3000,
        validar=_validar,
        cache=True,
    )


def sala_de(leitura: LeituraSala, origem: str) -> SalaConfig:
    return SalaConfig(
        grade=leitura.grade, estruturas=leitura.estruturas, celulas_bloqueadas=leitura.celulas_bloqueadas,
        ancora=leitura.ancora, origem_layout=origem,
    )
