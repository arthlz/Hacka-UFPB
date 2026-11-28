"""A4 Agentes-aluno (N) + Agente Turma (1).

Rodada 1: cada agente recebe o briefing do Orquestrador e devolve um parecer, todos em paralelo.
Rodada 2 (réplica): o Orquestrador publica um mural com o pedido e os atritos de cada agente; cada
um reage ao pedido de cada outro (apoia / complementa / conflita). É assim que os agentes conversam
entre si: pelo Orquestrador (quadro-negro), com custo linear em N e saída validada.
"""

import asyncio
from collections.abc import Callable

from .llm import LLM, VazamentoDados, bloco, carregar_prompt
from .schemas import (
    ORQUESTRADOR,
    TURMA,
    Parecer,
    ParecerAluno,
    ParecerAlunoLLM,
    ParecerTurma,
    ParecerTurmaLLM,
    PerfilAluno,
    PerfilTurma,
    Rascunho,
    Replica,
    ReplicaLLM,
    Restricoes,
    VetorPercepcao,
)
from .validacao import contem

Emitir = Callable[..., None]
_SEVERIDADE = {"alto": 0, "medio": 1, "baixo": 2}


def _textos_etapas(rascunho: Rascunho) -> dict[str, str]:
    return {e.etapa_id: f"{e.titulo}\n{e.descricao}\n{e.material}" for e in rascunho.etapas}


def _validar_referencias(etapas: dict[str, str], atritos, positivos, outras_ids=()) -> list[str]:
    erros = []
    for i, a in enumerate(atritos):
        if a.etapa_id not in etapas:
            erros.append(f"pontos_de_atrito[{i}].etapa_id '{a.etapa_id}' não existe; use um de {list(etapas)}")
        elif not contem(etapas[a.etapa_id], a.trecho_exato):
            erros.append(
                f"pontos_de_atrito[{i}].trecho_exato não aparece literalmente na etapa {a.etapa_id}: "
                f"'{a.trecho_exato[:90]}'. Copie um pedaço exato do texto da etapa."
            )
    for nome, etapa_id in [*((f"pontos_positivos[{i}]", p.etapa_id) for i, p in enumerate(positivos)), *outras_ids]:
        if etapa_id not in etapas:
            erros.append(f"{nome}.etapa_id '{etapa_id}' não existe; use um de {list(etapas)}")
    return erros


def _resumo_parecer(p: Parecer) -> str:
    return f"{len(p.pontos_de_atrito)} atrito(s); pedido: {p.pedido}"


async def _em_paralelo(ids: list[str], tarefas, rodada: int, emitir: Emitir) -> tuple[list, list[str]]:
    """Roda o lote; a falha de um agente é anunciada na hora e não derruba os demais (vazamento derruba)."""

    async def protegido(agente_id: str, tarefa):
        try:
            return await tarefa
        except VazamentoDados:
            raise
        except Exception as e:  # noqa: BLE001 - qualquer falha de um agente fica isolada nele
            emitir(rodada, agente_id, ORQUESTRADOR, "falha", f"{type(e).__name__}: {e}")
            return e

    resultados = await asyncio.gather(*(protegido(i, t) for i, t in zip(ids, tarefas)), return_exceptions=True)
    if vazou := next((r for r in resultados if isinstance(r, VazamentoDados)), None):
        raise vazou
    falhas = [i for i, r in zip(ids, resultados) if isinstance(r, BaseException)]
    return [r for r in resultados if not isinstance(r, BaseException)], falhas


async def rodada_pareceres(
    llm: LLM,
    alunos: list[PerfilAluno],
    turma: PerfilTurma,
    restricoes: Restricoes,
    rascunho: Rascunho,
    sala_txt: str,
    vetores: dict[str, VetorPercepcao],
    emitir: Emitir,
) -> tuple[list[Parecer], list[str]]:
    etapas = _textos_etapas(rascunho)

    async def aluno(perfil: PerfilAluno) -> ParecerAluno:
        vetor = vetores.get(perfil.agente_id)
        onde = f"carteira {vetor.posicao}, atrito {vetor.atrito} ({vetor.faixa})" if vetor else "sem posição"
        emitir(1, ORQUESTRADOR, perfil.agente_id, "briefing", f"rascunho ({len(etapas)} etapas) + perfil + {onde}")
        usuario = "\n".join([
            bloco("perfil", perfil.model_dump(mode="json", exclude={"posicao", "degradado"})),
            bloco("sala", sala_txt),
            bloco("seu_vetor", vetor or "Sem posição informada pelo professor."),
            bloco("restricoes", restricoes),
            bloco("rascunho", rascunho),
        ])
        saida = await llm.gerar(
            ParecerAlunoLLM,
            papel=f"r1:{perfil.agente_id}",
            sistema=carregar_prompt("aluno", agente_id=perfil.agente_id),
            usuario=usuario,
            temperatura=0.4,
            validar=lambda o: _validar_referencias(etapas, o.pontos_de_atrito, o.pontos_positivos),
        )
        parecer = ParecerAluno(**saida.model_dump(), agente_id=perfil.agente_id)
        emitir(1, perfil.agente_id, ORQUESTRADOR, "parecer", _resumo_parecer(parecer))
        return parecer

    async def agente_turma() -> ParecerTurma:
        emitir(1, ORQUESTRADOR, TURMA, "briefing", f"rascunho ({len(etapas)} etapas) + perfil da turma")
        usuario = "\n".join([
            bloco("perfil_turma", turma.model_dump(mode="json", exclude={"degradado"})),
            bloco("restricoes", restricoes),
            bloco("rascunho", rascunho),
        ])

        def validar(o: ParecerTurmaLLM) -> list[str]:
            cobertura = [(f"cobertura_bncc[{i}]", e) for i, c in enumerate(o.cobertura_bncc) for e in c.etapa_ids]
            return _validar_referencias(etapas, o.pontos_de_atrito, o.pontos_positivos, cobertura)

        saida = await llm.gerar(
            ParecerTurmaLLM,
            papel=f"r1:{TURMA}",
            sistema=carregar_prompt("turma", n_gerais=restricoes.alunos_sem_especificidade, serie=turma.serie),
            usuario=usuario,
            temperatura=0.4,
            validar=validar,
        )
        parecer = ParecerTurma(**saida.model_dump())
        emitir(1, TURMA, ORQUESTRADOR, "parecer", f"{_resumo_parecer(parecer)} | estima {parecer.minutos_estimados} min")
        return parecer

    ids = [p.agente_id for p in alunos] + [TURMA]
    return await _em_paralelo(ids, [*(aluno(p) for p in alunos), agente_turma()], 1, emitir)


def montar_mural(pareceres: list[Parecer]) -> dict[str, dict]:
    mural = {}
    for p in pareceres:
        atritos = sorted(p.pontos_de_atrito, key=lambda a: _SEVERIDADE[a.severidade])[:3]
        item = {
            "pedido": p.pedido,
            "atritos": [{"etapa_id": a.etapa_id, "motivo": a.motivo, "severidade": a.severidade} for a in atritos],
        }
        if isinstance(p, ParecerAluno):
            item |= {"barreiras_espaciais": p.barreiras_espaciais[:2], "alertas": [a.texto for a in p.alertas]}
        else:
            item |= {"riscos_de_ritmo": p.riscos_de_ritmo[:3], "minutos_estimados": p.minutos_estimados}
        mural[p.agente_id] = item
    return mural


async def rodada_replica(
    llm: LLM,
    pareceres: list[Parecer],
    alunos: list[PerfilAluno],
    turma: PerfilTurma,
    restricoes: Restricoes,
    emitir: Emitir,
) -> tuple[list[Replica], list[str]]:
    mural = montar_mural(pareceres)
    perfis = {p.agente_id: p for p in alunos}
    emitir(2, ORQUESTRADOR, "TODOS", "mural", f"{len(mural)} pedidos publicados ({', '.join(mural)})")

    async def replicar(agente_id: str) -> Replica:
        outros = {i: item for i, item in mural.items() if i != agente_id}

        def validar(r: ReplicaLLM) -> list[str]:
            para = [x.para for x in r.reacoes]
            faltam = sorted(set(outros) - set(para))
            sobram = sorted(set(para) - set(outros))
            repetidos = sorted({x for x in para if para.count(x) > 1})
            return [
                *([f"faltam reações para {faltam}"] if faltam else []),
                *([f"reações para ids fora do mural ou para você mesmo: {sobram}"] if sobram else []),
                *([f"mais de uma reação para {repetidos}"] if repetidos else []),
            ]

        if agente_id == TURMA:
            quem = f"o Agente Turma ({restricoes.alunos_sem_especificidade} alunos sem necessidades específicas)"
            perfil = turma.model_dump(mode="json", exclude={"degradado"})
        else:
            quem = agente_id
            perfil = perfis[agente_id].model_dump(mode="json", exclude={"posicao", "degradado"})
        usuario = "\n".join([
            bloco("seu_perfil", perfil),
            bloco("seu_parecer", mural[agente_id]),
            bloco("restricoes", restricoes),
            bloco("mural", outros),
        ])
        saida = await llm.gerar(
            ReplicaLLM,
            papel=f"r2:{agente_id}",
            sistema=carregar_prompt("replica", quem=quem),
            usuario=usuario,
            temperatura=0.4,
            validar=validar,
        )
        replica = Replica(**saida.model_dump(), agente_id=agente_id)
        for r in replica.reacoes:
            emitir(2, agente_id, r.para, "reacao", f"{r.posicao}: {r.motivo}")
        emitir(2, agente_id, ORQUESTRADOR, "replica", f"pedido revisado: {replica.pedido_revisado}")
        return replica

    return await _em_paralelo(list(mural), [replicar(i) for i in mural], 2, emitir)


def pares_em_conflito(replicas: list[Replica]) -> list[tuple[str, str]]:
    return sorted({tuple(sorted((r.agente_id, x.para))) for r in replicas for x in r.reacoes if x.posicao == "conflita"})
