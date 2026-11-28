"""Verificação da orquestração com as personas. É harness de teste: nada daqui chega aos agentes.

Duas camadas: critérios conferidos por código (espaço no layout final e regras rígidas no plano) e
critérios pedagógicos auditados por um modelo independente, com evidência literal obrigatória.
"""

import asyncio

from .classroom import celulas_da_estrutura, distancia
from .llm import LLM, FalhaLLM, bloco, carregar_prompt
from .schemas import (
    TURMA,
    AuditoriaLLM,
    CheckCodigo,
    CriterioAuditado,
    Run,
    SalaConfig,
    VerificacaoPersona,
    VetorPercepcao,
)
from .validacao import contem, textos, violacoes


def checks_espaciais(criterios: dict, antes: VetorPercepcao | None, depois: VetorPercepcao | None,
                     sala: SalaConfig) -> list[CheckCodigo]:
    if depois is None:
        return [CheckCodigo(criterio="espaço: aluno posicionado na sala", ok=False, valor="sem posição")]

    def perto(v: VetorPercepcao | None, tipo: str) -> int:
        cs = [c for e in sala.estruturas if e.tipo == tipo for c in celulas_da_estrutura(sala.grade, e)]
        return min((distancia(v.posicao, c) for c in cs), default=99) if v else -1

    regras = []
    if (x := criterios.get("exposicao_ruido_max")) is not None:
        regras.append((f"exposição a ruído ≤ {x}", lambda v, x=x: v.exposicao_ruido <= x, lambda v: f"{v.exposicao_ruido:.2f}"))
    if (x := criterios.get("dist_quadro_max")) is not None:
        regras.append((f"distância do quadro ≤ {x}", lambda v, x=x: v.dist_quadro <= x, lambda v: f"{v.dist_quadro:.2f}"))
    if (x := criterios.get("fila_max")) is not None:
        regras.append((f"até a fila {x}", lambda v, x=x: v.posicao.fila <= x, lambda v: f"fila {v.posicao.fila}"))
    if (x := criterios.get("ancora_adjacente")) is not None:
        regras.append(("colega-âncora ao lado", lambda v, x=x: v.ancora_adjacente == x, lambda v: "sim" if v.ancora_adjacente else "não"))
    for tipo in criterios.get("longe_de", []):
        regras.append((f"afastado de {tipo} (2+ carteiras)", lambda v, t=tipo: perto(v, t) > 1,
                       lambda v, t=tipo: f"{perto(v, t)} carteira(s)"))
    return [
        CheckCodigo(criterio=f"espaço: {nome}", ok=ok(depois), valor=f"{fmt(antes) if antes else '—'} → {fmt(depois)}")
        for nome, ok, fmt in regras
    ]


def checks_regras(run: Run) -> list[CheckCodigo]:
    """Regras rígidas da aula conferidas no plano publicado."""
    r, plano = run.restricoes, run.juiz.plano
    total = sum(e.minutos for e in plano.etapas)
    fora = sorted({x for e in plano.etapas for x in e.recursos} - set(r.recursos))
    textos_publicados = [f"{e.titulo}. {e.descricao}" for e in plano.etapas]
    textos_publicados += [a.descricao for a in run.juiz.ajustes_dua]
    textos_publicados += [it.acao for m in run.juiz.micro_adaptacoes for it in m.itens]
    achados = [v for t in textos_publicados for v in violacoes(t, r)]
    longos = [v for v in achados if "atendimento individual" in v]
    return [
        CheckCodigo(criterio=f"regra: plano cabe em {r.duracao_min} min", ok=total <= r.duracao_min, valor=f"{total} min"),
        CheckCodigo(criterio="regra: só recursos disponíveis", ok=not fora and len(achados) == len(longos),
                    valor=", ".join(fora) or (achados[0] if len(achados) > len(longos) else "ok")),
        CheckCodigo(criterio="regra: sem atendimento individual longo (sem mediador)" if not r.mediador else
                    "regra: atendimento individual (há mediador)", ok=not longos, valor=longos[0] if longos else "ok"),
    ]


async def auditar(llm: LLM, agente_id: str, criterios: list[str], run: Run) -> list[CriterioAuditado]:
    resultado = {
        "juiz": run.juiz.model_dump(mode="json"),
        "remanejamento": [m.model_dump(mode="json") for m in run.remanejamento.aceitos] if run.remanejamento else [],
    }
    corpus = "\n".join(textos(resultado))

    def validar(a: AuditoriaLLM) -> list[str]:
        indices = sorted(c.indice for c in a.criterios)
        erros = [] if indices == list(range(len(criterios))) else [
            f"use exatamente os índices {list(range(len(criterios)))}, um por critério; veio {indices}"]
        erros += [
            f"critério {c.indice}: a evidência não aparece literalmente no resultado; copie um trecho exato "
            "ou marque atendido=false"
            for c in a.criterios if c.atendido and not contem(corpus, c.evidencia)
        ]
        return erros

    usuario = bloco("criterios", "\n".join(f"{i}. {c}" for i, c in enumerate(criterios))) + "\n" + bloco("resultado_do_juiz", resultado)
    saida = await llm.gerar(
        AuditoriaLLM, papel=f"auditor:{agente_id}", sistema=carregar_prompt("auditor", agente_id=agente_id),
        usuario=usuario, temperatura=0.0, validar=validar,
    )
    por_indice = {c.indice: c for c in saida.criterios}
    return [
        CriterioAuditado(criterio=c, atendido=por_indice[i].atendido, evidencia=por_indice[i].evidencia,
                         comentario=por_indice[i].comentario)
        for i, c in enumerate(criterios)
    ]


async def verificar(llm: LLM, run: Run, oraculo: dict) -> list[VerificacaoPersona]:
    if not run.juiz:
        return []
    antes = {v.agente_id: v for v in run.remanejamento.vetores_antes} if run.remanejamento else {}
    depois = {v.agente_id: v for v in run.remanejamento.vetores_depois} if run.remanejamento else {}
    presentes = {a.agente_id for a in run.alunos} | {TURMA}

    async def uma(agente_id: str) -> VerificacaoPersona:
        criterios = oraculo[agente_id]
        v = VerificacaoPersona(agente_id=agente_id)
        if criterios.get("espacial"):
            v.codigo += checks_espaciais(criterios["espacial"], antes.get(agente_id), depois.get(agente_id), run.sala)
        if criterios.get("regras"):
            v.codigo += checks_regras(run)
        if criterios.get("pedagogico"):
            try:
                v.pedagogico = await auditar(llm, agente_id, criterios["pedagogico"], run)
            except FalhaLLM as e:
                v.erro = str(e)
        return v

    ids = [i for i in oraculo if not i.startswith("_") and i in presentes]
    return list(await asyncio.gather(*(uma(i) for i in ids)))
