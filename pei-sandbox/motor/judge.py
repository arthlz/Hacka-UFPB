"""A5 Orquestrador-Juiz: uma chamada por aula, saída validada por código e remanejamento medido."""

from collections.abc import Callable

from . import classroom as sala_mod
from .agents import pares_em_conflito
from .classroom import Campos, Layout
from .config import Config
from .llm import LLM, bloco, carregar_prompt
from .schemas import (
    ORQUESTRADOR,
    RASCUNHO,
    TURMA,
    Movimento,
    Parecer,
    PerfilAluno,
    Pos,
    Rascunho,
    Remanejamento,
    Replica,
    Restricoes,
    SaidaJuiz,
    SalaConfig,
)
from .validacao import violacoes


def validar_saida(s: SaidaJuiz, avaliados: list[str], restricoes: Restricoes, conflitos: list[tuple[str, str]],
                  lacunas: dict[str, int] | None = None) -> list[str]:
    erros = []
    ids_plano = [e.etapa_id for e in s.plano.etapas]
    validos = set(ids_plano)
    if len(validos) != len(ids_plano):
        erros.append(f"etapa_id repetido no plano: {ids_plano}")
    total = sum(e.minutos for e in s.plano.etapas)
    if total > restricoes.duracao_min:
        erros.append(f"o plano soma {total} min; o máximo é {restricoes.duracao_min}")
    for e in s.plano.etapas:
        fora = sorted(set(e.recursos) - set(restricoes.recursos))
        if fora:
            erros.append(f"etapa {e.etapa_id} usa recursos indisponíveis {fora}")
        erros += [f"etapa {e.etapa_id}: {v}" for v in violacoes(f"{e.titulo}. {e.descricao}", restricoes)]

    micro = [m.agente_id for m in s.micro_adaptacoes]
    if faltam := sorted(set(avaliados) - set(micro)):
        erros.append(f"faltam micro_adaptacoes para {faltam}")
    if extras := sorted(set(micro) - set(avaliados)):
        erros.append(f"micro_adaptacoes para ids não avaliados {extras}; só valem {avaliados}")
    if repetidos := sorted({m for m in micro if micro.count(m) > 1}):
        erros.append(f"mais de uma entrada de micro_adaptacoes para {repetidos}")

    pessoas = set(avaliados) | {TURMA}
    for i, a in enumerate(s.ajustes_dua):
        if ruins := sorted(set(a.etapa_ids) - validos):
            erros.append(f"ajustes_dua[{i}] cita etapas inexistentes {ruins}; o plano tem {ids_plano}")
        if ruins := sorted(set(a.beneficiados) - pessoas):
            erros.append(f"ajustes_dua[{i}].beneficiados com ids inválidos {ruins}")
        erros += [f"ajustes_dua[{i}]: {v}" for v in violacoes(a.descricao, restricoes)]
    for m in s.micro_adaptacoes:
        for it in m.itens:
            if it.etapa_id not in validos:
                erros.append(f"micro_adaptacoes de {m.agente_id} cita etapa inexistente '{it.etapa_id}'")
            erros += [f"micro_adaptacoes de {m.agente_id}: {v}" for v in violacoes(it.acao, restricoes)]
        esperadas = {f"L{i}" for i in range(1, (lacunas or {}).get(m.agente_id, 0) + 1)}
        tratadas = {x for it in m.itens for x in it.lacunas}
        if faltam := sorted(esperadas - tratadas):
            erros.append(f"micro_adaptacoes de {m.agente_id} não tratam as lacunas {faltam} do perfil; "
                         "cada lacuna precisa de ao menos um item com o id dela em `lacunas`")
        if ruins := sorted(tratadas - esperadas):
            erros.append(f"micro_adaptacoes de {m.agente_id} citam lacunas inexistentes {ruins}; o perfil tem {sorted(esperadas)}")
    gasto = sum(it.minutos_professor for m in s.micro_adaptacoes for it in m.itens)
    if gasto > restricoes.teto_minutos_professor:
        erros.append(f"micro-adaptações somam {gasto} min de professor; o teto é {restricoes.teto_minutos_professor}")

    resolvidos = {frozenset(c.agentes) for c in s.conflitos_resolvidos}
    if faltam := [list(p) for p in conflitos if frozenset(p) not in resolvidos]:
        erros.append(f"conflitos da réplica sem decisão em conflitos_resolvidos: {faltam}")
    for v in s.vetos:
        if v.origem not in pessoas | {RASCUNHO}:
            erros.append(f"veto com origem inválida '{v.origem}'; use um agente avaliado ou RASCUNHO")
    return erros


def remanejar(saida: SaidaJuiz, sala: SalaConfig, campos: Campos, alunos: list[PerfilAluno], layout: Layout) -> Remanejamento:
    """Valida movimento a movimento, mede antes × depois e usa o otimizador só como rede de segurança."""
    proposto, aceitos, descartados = sala_mod.aplicar_remanejamento(sala, campos, layout, saida.remanejamento, alunos)
    antes = sala_mod.vetores(alunos, layout, campos)
    media_antes, criticos_antes = sala_mod.resumo_atrito(antes)
    final, usou, motivo = proposto, False, ""
    if sala_mod.resumo_atrito(sala_mod.vetores(alunos, final, campos))[1]:
        reparado = sala_mod.reparar_criticos(sala, campos, alunos, final)
        if reparado != final:
            final, usou, motivo = reparado, True, "aluno seguia em faixa crítica com carteira melhor livre"
    if media_antes > 0 and sala_mod.resumo_atrito(sala_mod.vetores(alunos, final, campos))[0] >= media_antes:
        final, usou, motivo = sala_mod.otimizar(sala, campos, alunos, layout), True, "a proposta não reduziu o atrito médio"
    do_juiz = {m.id: m for m in aceitos}
    movimentos = [
        do_juiz[i] if i in do_juiz and do_juiz[i].para == p else
        Movimento(id=i, de=layout.get(i), para=p, motivo="Ajuste do otimizador: carteira livre de menor atrito.", origem="otimizador")
        for i, p in final.items()
        if layout.get(i) != p
    ]
    depois = sala_mod.vetores(alunos, final, campos)
    media_depois, criticos_depois = sala_mod.resumo_atrito(depois)
    return Remanejamento(
        aceitos=movimentos, descartados=descartados, usou_otimizador=usou, motivo_otimizador=motivo,
        layout_antes=layout, layout_depois=final, vetores_antes=antes, vetores_depois=depois,
        atrito_medio_antes=media_antes, atrito_medio_depois=media_depois,
        criticos_antes=criticos_antes, criticos_depois=criticos_depois,
    )


async def julgar(
    llm: LLM,
    cfg: Config,
    *,
    alunos: list[PerfilAluno],
    restricoes: Restricoes,
    sala: SalaConfig,
    campos: Campos,
    layout: Layout,
    rascunho: Rascunho,
    pareceres: list[Parecer],
    replicas: list[Replica],
    nao_avaliados: list[str],
    emitir: Callable[..., None],
) -> tuple[SaidaJuiz, Remanejamento]:
    avaliados = [p.agente_id for p in pareceres if p.tipo == "aluno"]
    conflitos = pares_em_conflito(replicas)
    g = sala.grade
    matriz = lambda campo: [[campo[Pos(col=c, fila=f)] for c in range(g.cols)] for f in range(g.filas)]
    candidatos = {
        p.agente_id: [{"posicao": pos, "atrito": a} for pos, a in sala_mod.candidatos(p, sala, campos, layout)]
        for p in alunos
    }
    perfis = [
        p.model_dump(mode="json", include={"agente_id", "necessidades", "forcas", "cuidados", "requisitos_espaciais",
                                          "pesos_espaciais", "diretrizes_comunicacao"})
        | {"lacunas": [{"id": f"L{i}", **lac.model_dump()} for i, lac in enumerate(p.lacunas, 1)]}
        for p in alunos if p.agente_id in avaliados
    ]
    lacunas = {p.agente_id: len(p.lacunas) for p in alunos if p.agente_id in avaliados}
    sistema = carregar_prompt(
        "juiz",
        recursos=", ".join(restricoes.recursos),
        mediador="sim" if restricoes.mediador else "não",
        total_alunos=restricoes.total_alunos,
        duracao=restricoes.duracao_min,
        avaliados=", ".join(avaliados) or "nenhum",
        teto=restricoes.teto_minutos_professor,
        conflitos="; ".join(" × ".join(p) for p in conflitos) or "nenhum",
        nao_avaliados=", ".join(nao_avaliados) or "nenhum",
    )
    usuario = "\n".join([
        bloco("restricoes", restricoes),
        bloco("sala", sala_mod.render_texto(sala, layout)),
        bloco("formula_atrito", sala_mod.FORMULA),
        bloco("campos_por_carteira", {"linhas": "fila 0 (frente) até a última; colunas da esquerda para a direita",
                                      "exposicao_ruido": matriz(campos.exposicao_ruido),
                                      "dist_quadro": matriz(campos.dist_quadro)}),
        bloco("vetores_atuais", sala_mod.vetores(alunos, layout, campos)),
        bloco("candidatos", candidatos),
        bloco("perfis", perfis),
        bloco("rascunho", rascunho),
        bloco("pareceres", pareceres),
        bloco("replicas", replicas),
    ])
    emitir(3, ORQUESTRADOR, "JUIZ", "dossie",
           f"{len(pareceres)} pareceres, {len(replicas)} réplicas, {len(conflitos)} conflito(s), sala {g.cols}x{g.filas}")
    saida = await llm.gerar(
        SaidaJuiz,
        papel="juiz",
        sistema=sistema,
        usuario=usuario,
        modelo=cfg.judge_model,
        raciocinio=cfg.judge_reasoning_effort if cfg.judge_reasoning else None,
        temperatura=0.2,
        max_tokens=16000,
        timeout=cfg.judge_timeout_s,
        validar=lambda s: validar_saida(s, avaliados, restricoes, conflitos, lacunas),
        max_retries=3,
    )
    total = sum(e.minutos for e in saida.plano.etapas)
    emitir(3, "JUIZ", "TODOS", "sintese",
           f"plano com {len(saida.plano.etapas)} etapas ({total} min), {len(saida.ajustes_dua)} ajuste(s) DUA, "
           f"{len(saida.conflitos_resolvidos)} conflito(s) resolvido(s)")
    for v in saida.vetos:
        emitir(3, "JUIZ", v.origem, "veto", f"{v.sugestao} → {v.alternativa}")
    for m in saida.micro_adaptacoes:
        emitir(3, "JUIZ", m.agente_id, "micro_adaptacao", "; ".join(it.acao for it in m.itens))
    rem = remanejar(saida, sala, campos, alunos, layout)
    for m in rem.aceitos:
        emitir(3, "JUIZ" if m.origem == "juiz" else "OTIMIZADOR", m.id, "remanejamento", f"{m.de} → {m.para}: {m.motivo}")
    for d in rem.descartados:
        emitir(3, ORQUESTRADOR, d.movimento.id, "aviso", f"movimento para {d.movimento.para} descartado: {d.erro}")
    return saida, rem
