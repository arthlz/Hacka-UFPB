"""Etapas dos agentes DeepSeek: Visão, Estruturador, Planejador, Agentes R1/R2, Juiz e Slides."""

import asyncio
import re
from collections.abc import Awaitable, Callable
from pathlib import Path

from app.config import Settings

from . import bncc as bncc_mod
from . import classroom as sala_mod
from .classroom import Campos, Layout, reconciliar_cadeiras_grade
from .inclusao import violacoes_de_inclusao
from .llm import DeepSeekClient, ImagemMemoria, bloco, carregar_prompt
from .schemas import (
    ORQUESTRADOR,
    RASCUNHO,
    TURMA,
    AnaliseVisualSala,
    AnaliseVisualSalaLLM,
    Cuidados,
    DocumentoBaseSlides,
    DocumentoBaseSlidesLLM,
    HabilidadesAulaLLM,
    Movimento,
    Parecer,
    ParecerAluno,
    ParecerAlunoLLM,
    ParecerTurma,
    ParecerTurmaLLM,
    PerfilAluno,
    PerfilAlunoLLM,
    PerfilTurma,
    Pesos,
    Pos,
    Rascunho,
    Remanejamento,
    Replica,
    ReplicaLLM,
    Requisitos,
    Restricoes,
    SaidaJuiz,
    SalaConfirmada,
    SinteseTurmaLLM,
    TurmaFormularioInput,
    VetorPercepcao,
)
from .validacao import contem, violacoes

BNCC_DIR = Path(__file__).parent / "bncc"
_BNCC_PADRAO = re.compile(r"^(EF\d{2}[A-Z]{2}\d{2}|EM13[A-Z]{3}\d{3})$")
_SEVERIDADE = {"alto": 0, "medio": 1, "baixo": 2}
_PROIBIDOS_SLIDE = re.compile(
    r"\b(?:ALUNO_\w+|ALUNO\s+[A-Z0-9]+\b|TDAH|TEA\b|autism\w*|dislexi\w*)\b",
    re.IGNORECASE,
)

Notificar = Callable[[int, str, str, str, str], Awaitable[None]]


def catalogo_bncc(disciplina: str) -> dict[str, str]:
    _, habilidades = bncc_mod.carregar(disciplina)
    return bncc_mod.texto_para_prompt(habilidades)


def disciplinas_com_catalogo() -> list[str]:
    return sorted(p.stem for p in BNCC_DIR.glob("*.json"))


# --- 1. Análise visual da sala (com contagem de cadeiras para confirmação) -------------------


async def analisar_imagens_sala(
    llm: DeepSeekClient, imagens: list[ImagemMemoria], observacao_limpa: str
) -> AnaliseVisualSala:
    def validar(leitura: AnaliseVisualSalaLLM) -> list[str]:
        erros: list[str] = []
        rotulos = [m.marcador.strip().upper() for m in leitura.marcadores]
        if len(set(rotulos)) != len(rotulos):
            erros.append("marcador de aluno repetido na leitura da imagem")
        posicoes = [m.posicao for m in leitura.marcadores] + (
            [leitura.ancora_sugerida] if leitura.ancora_sugerida else []
        )
        if len(set(posicoes)) != len(posicoes):
            erros.append("dois marcadores na mesma posição da grade")
        return erros

    usuario = (
        bloco("observacao_professor", observacao_limpa or "(sem observação adicional)")
        + f"\nImagens enviadas pelo professor: {len(imagens)}."
    )
    bruto = await llm.gerar(
        AnaliseVisualSalaLLM,
        papel="visao_sala",
        sistema=carregar_prompt("visao_sala"),
        usuario=usuario,
        modelo=llm.settings.vision_model,
        imagens=imagens,
        temperatura=0.0,
        max_tokens=3000,
        validar=validar,
    )
    ocupadas = {m.posicao for m in bruto.marcadores} | (
        {bruto.ancora_sugerida} if bruto.ancora_sugerida else set()
    )
    grade, sem_carteira, cadeiras = reconciliar_cadeiras_grade(
        bruto.total_cadeiras, bruto.grade_sugerida, bruto.celulas_sem_carteira, ocupadas
    )
    marcadores = [m for m in bruto.marcadores if grade.contem(m.posicao)]
    ancora = (
        bruto.ancora_sugerida
        if bruto.ancora_sugerida and grade.contem(bruto.ancora_sugerida)
        else None
    )
    recursos = list(dict.fromkeys(["quadro", *bruto.recursos_detectados]))
    return AnaliseVisualSala(
        total_cadeiras=cadeiras,
        grade_sugerida=grade,
        celulas_sem_carteira=sem_carteira,
        estruturas=bruto.estruturas,
        recursos_detectados=recursos,
        carteiras_moveis=bruto.carteiras_moveis,
        ancora_sugerida=ancora,
        marcadores=marcadores,
        confianca=bruto.confianca,
        itens_observados=bruto.itens_observados,
    )


# --- 2. Estruturador dos campos de formulário do professor -----------------------------------


async def estruturar_aluno(
    llm: DeepSeekClient, agente_id: str, descricao_limpa: str, posicao: Pos | None
) -> PerfilAluno:
    saida = await llm.gerar(
        PerfilAlunoLLM,
        papel=f"estruturador:{agente_id}",
        sistema=carregar_prompt("estruturador_aluno", agente_id=agente_id),
        usuario=bloco("descricao_professor", descricao_limpa),
        temperatura=0.1,
    )
    return PerfilAluno(
        **saida.model_dump(),
        agente_id=agente_id,
        descricao=descricao_limpa,
        posicao=posicao,
    )


def perfil_aluno_minimo(
    agente_id: str, descricao_limpa: str, posicao: Pos | None
) -> PerfilAluno:
    return PerfilAluno(
        agente_id=agente_id,
        descricao=descricao_limpa,
        posicao=posicao,
        necessidades=[],
        forcas=[],
        lacunas=[],
        cuidados=Cuidados(),
        requisitos_espaciais=Requisitos(),
        pesos_espaciais=Pesos(visao=0.5, sens_ruido=0.5),
        diretrizes_comunicacao=[],
        degradado=True,
    )


async def estruturar_turma(
    llm: DeepSeekClient, form: TurmaFormularioInput
) -> PerfilTurma:
    relato = f"Descrição geral da turma:\n{form.descricao_turma}\n\nDinâmica de sala:\n{form.dinamica_sala}"
    sintese = await llm.gerar(
        SinteseTurmaLLM,
        papel="estruturador:TURMA",
        sistema=carregar_prompt("estruturador_turma"),
        usuario=bloco("relato_turma", relato),
        temperatura=0.1,
    )
    return PerfilTurma(
        serie=form.serie,
        total_alunos=form.total_alunos,
        duracao_min=form.duracao_min,
        mediador=form.mediador,
        recursos=list(dict.fromkeys(form.recursos)),
        nivel_ruido_base=form.nivel_ruido_base,
        nivel_medio=sintese.nivel_medio,
        ritmo=sintese.ritmo,
        observacoes=sintese.observacoes,
        descricao_turma=form.descricao_turma,
        dinamica_sala=form.dinamica_sala,
    )


def perfil_turma_minimo(form: TurmaFormularioInput) -> PerfilTurma:
    return PerfilTurma(
        serie=form.serie,
        total_alunos=form.total_alunos,
        duracao_min=form.duracao_min,
        mediador=form.mediador,
        recursos=list(dict.fromkeys(form.recursos)),
        nivel_ruido_base=form.nivel_ruido_base,
        nivel_medio=form.descricao_turma[:200],
        ritmo="medio",
        observacoes=[form.dinamica_sala[:220]],
        descricao_turma=form.descricao_turma,
        dinamica_sala=form.dinamica_sala,
        degradado=True,
    )


# --- 3. BNCC + Planejador (ancorado no conteúdo base do capítulo do livro, quando enviado) ---


async def resolver_bncc_aula(
    llm: DeepSeekClient,
    disciplina: str,
    assunto: str,
    serie: str,
    escolhidas: list[str] | None = None,
) -> tuple[list[str], list[str]]:
    """Se o professor já confirmou as habilidades, usa exatamente essas e não chama o modelo."""
    if escolhidas:
        return list(dict.fromkeys(escolhidas)), []

    catalogo = catalogo_bncc(disciplina)

    def validar(saida: HabilidadesAulaLLM) -> list[str]:
        if catalogo:
            fora = [c for c in saida.habilidades_bncc if c not in catalogo]
            return (
                [
                    f"códigos fora de <catalogo_bncc>: {fora}; escolha só códigos do catálogo ou deixe vazio"
                ]
                if fora
                else []
            )
        ruins = [c for c in saida.habilidades_bncc if not _BNCC_PADRAO.match(c)]
        return [f"códigos BNCC fora do padrão oficial: {ruins}"] if ruins else []

    usuario = "\n".join(
        [
            bloco("disciplina", disciplina),
            bloco("assunto", assunto),
            bloco("serie", serie),
            *([bloco("catalogo_bncc", catalogo)] if catalogo else []),
        ]
    )
    saida = await llm.gerar(
        HabilidadesAulaLLM,
        papel="bncc_aula",
        sistema=carregar_prompt(
            "bncc_aula", disciplina=disciplina, assunto=assunto, serie=serie
        ),
        usuario=usuario,
        temperatura=0.0,
        max_tokens=1200,
        validar=validar,
    )
    return saida.habilidades_bncc, saida.suposicoes


async def planejar_rascunho(
    llm: DeepSeekClient,
    *,
    disciplina: str,
    assunto: str,
    turma: PerfilTurma,
    restricoes: Restricoes,
    habilidades_bncc: list[str],
    conteudo_base_limpo: str,
    roteiro_basico: str = "",
) -> Rascunho:
    def validar(r: Rascunho) -> list[str]:
        erros: list[str] = []
        ids = [e.etapa_id for e in r.etapas]
        esperado = [f"e{i}" for i in range(1, len(ids) + 1)]
        if ids != esperado:
            erros.append(f"etapa_id deve seguir {esperado}, veio {ids}")
        total = sum(e.minutos for e in r.etapas)
        if total != restricoes.duracao_min:
            erros.append(
                f"a soma dos minutos é {total}; deve ser exatamente {restricoes.duracao_min}"
            )
        fora = sorted(
            {x for e in r.etapas for x in e.recursos} - set(restricoes.recursos)
        )
        if fora:
            erros.append(
                f"recursos indisponíveis {fora}; disponíveis: {restricoes.recursos}"
            )
        for e in r.etapas:
            erros += [
                f"etapa {e.etapa_id}: {v}"
                for v in violacoes(f"{e.titulo} {e.descricao} {e.material}", restricoes)
            ]
        return erros

    sistema = carregar_prompt(
        "planejador",
        disciplina=disciplina,
        assunto=assunto,
        serie=turma.serie,
        duracao=restricoes.duracao_min,
        recursos=", ".join(restricoes.recursos),
    )
    perfil = turma.model_dump(mode="json", exclude={"agente_id", "degradado"})
    usuario = "\n".join(
        [
            bloco("perfil_turma", perfil),
            bloco("habilidades_bncc", habilidades_bncc),
            bloco("restricoes", restricoes),
            bloco(
                "roteiro_basico_professor",
                roteiro_basico[:6000] if roteiro_basico else "",
            ),
            bloco(
                "conteudo_base_professor",
                conteudo_base_limpo[:24000] if conteudo_base_limpo else "",
            ),
        ]
    )
    return await llm.gerar(
        Rascunho,
        papel="planejador",
        sistema=sistema,
        usuario=usuario,
        temperatura=0.4,
        max_tokens=6000,
        validar=validar,
    )


# --- 4. Rodada 1 (pareceres paralelos) e Rodada 2 (mural de réplicas) ------------------------


def _textos_etapas(rascunho: Rascunho) -> dict[str, str]:
    return {
        e.etapa_id: f"{e.titulo}\n{e.descricao}\n{e.material}" for e in rascunho.etapas
    }


def _validar_referencias(
    etapas: dict[str, str], atritos, positivos, outras_ids=()
) -> list[str]:
    erros: list[str] = []
    for i, a in enumerate(atritos):
        if a.etapa_id not in etapas:
            erros.append(
                f"pontos_de_atrito[{i}].etapa_id '{a.etapa_id}' não existe; use {list(etapas)}"
            )
        elif not contem(etapas[a.etapa_id], a.trecho_exato):
            erros.append(
                f"pontos_de_atrito[{i}].trecho_exato não aparece literalmente na etapa {a.etapa_id}: "
                f"'{a.trecho_exato[:90]}'. Copie um trecho exato do rascunho."
            )
    for nome, etapa_id in [
        *((f"pontos_positivos[{i}]", p.etapa_id) for i, p in enumerate(positivos)),
        *outras_ids,
    ]:
        if etapa_id not in etapas:
            erros.append(f"{nome}.etapa_id '{etapa_id}' não existe; use {list(etapas)}")
    return erros


async def rodada_pareceres(
    llm: DeepSeekClient,
    *,
    alunos: list[PerfilAluno],
    turma: PerfilTurma,
    habilidades_bncc: list[str],
    restricoes: Restricoes,
    rascunho: Rascunho,
    sala_txt: str,
    vetores: dict[str, VetorPercepcao],
    notificar: Notificar,
    ao_concluir_parecer: Callable[[Parecer, int, int], Awaitable[None]],
) -> tuple[list[Parecer], list[str]]:
    etapas = _textos_etapas(rascunho)

    async def rodar_aluno(perfil: PerfilAluno) -> tuple[str, Parecer | Exception]:
        vetor_atual = vetores.get(perfil.agente_id)
        onde = (
            f"carteira {vetor_atual.posicao}, atrito {vetor_atual.atrito} ({vetor_atual.faixa})"
            if vetor_atual
            else "sem carteira marcada"
        )
        await notificar(
            1,
            ORQUESTRADOR,
            perfil.agente_id,
            "briefing",
            f"rascunho ({len(etapas)} etapas) + {onde}",
        )
        usuario = "\n".join(
            [
                bloco(
                    "perfil",
                    perfil.model_dump(mode="json", exclude={"posicao", "degradado"}),
                ),
                bloco("sala", sala_txt),
                bloco(
                    "seu_vetor",
                    vetor_atual or "Sem posição inicial informada na grade.",
                ),
                bloco("restricoes", restricoes),
                bloco("rascunho", rascunho),
            ]
        )
        try:
            saida = await llm.gerar(
                ParecerAlunoLLM,
                papel=f"r1:{perfil.agente_id}",
                sistema=carregar_prompt("aluno", agente_id=perfil.agente_id),
                usuario=usuario,
                temperatura=0.35,
                validar=lambda o: _validar_referencias(
                    etapas, o.pontos_de_atrito, o.pontos_positivos
                ),
            )
            return perfil.agente_id, ParecerAluno(
                **saida.model_dump(), agente_id=perfil.agente_id
            )
        except Exception as e:  # noqa: BLE001
            return perfil.agente_id, e

    async def rodar_turma() -> tuple[str, Parecer | Exception]:
        await notificar(
            1,
            ORQUESTRADOR,
            TURMA,
            "briefing",
            f"rascunho ({len(etapas)} etapas) + perfil coletivo",
        )
        usuario = "\n".join(
            [
                bloco(
                    "perfil_turma", turma.model_dump(mode="json", exclude={"degradado"})
                ),
                bloco("habilidades_bncc", habilidades_bncc),
                bloco("restricoes", restricoes),
                bloco("rascunho", rascunho),
            ]
        )

        def validar(o: ParecerTurmaLLM) -> list[str]:
            cobertura = [
                (f"cobertura_bncc[{i}]", e)
                for i, c in enumerate(o.cobertura_bncc)
                for e in c.etapa_ids
            ]
            return _validar_referencias(
                etapas, o.pontos_de_atrito, o.pontos_positivos, cobertura
            )

        try:
            saida = await llm.gerar(
                ParecerTurmaLLM,
                papel=f"r1:{TURMA}",
                sistema=carregar_prompt(
                    "turma",
                    n_gerais=restricoes.alunos_sem_especificidade,
                    serie=turma.serie,
                ),
                usuario=usuario,
                temperatura=0.35,
                validar=validar,
            )
            return TURMA, ParecerTurma(**saida.model_dump())
        except Exception as e:  # noqa: BLE001
            return TURMA, e

    tarefas = [asyncio.create_task(rodar_aluno(p)) for p in alunos] + [
        asyncio.create_task(rodar_turma())
    ]
    total = len(tarefas)
    pareceres: list[Parecer] = []
    falhas: list[str] = []
    try:
        for concluidos, pronta in enumerate(asyncio.as_completed(tarefas), 1):
            agente_id, resultado = await pronta
            if isinstance(resultado, Exception):
                falhas.append(agente_id)
                await notificar(
                    1,
                    agente_id,
                    ORQUESTRADOR,
                    "falha",
                    f"{type(resultado).__name__}: {resultado}",
                )
                continue
            pareceres.append(resultado)
            extra = (
                f" | estima {resultado.minutos_estimados} min"
                if isinstance(resultado, ParecerTurma)
                else ""
            )
            await notificar(
                1,
                agente_id,
                ORQUESTRADOR,
                "parecer",
                f"{len(resultado.pontos_de_atrito)} ponto(s) de atrito{extra} · {resultado.pedido}",
            )
            await ao_concluir_parecer(resultado, concluidos, total)
    finally:
        for t in tarefas:
            if not t.done():
                t.cancel()
        await asyncio.gather(*tarefas, return_exceptions=True)

    ordem_ids = {p.agente_id: idx for idx, p in enumerate(alunos)} | {
        TURMA: len(alunos)
    }
    pareceres.sort(key=lambda p: ordem_ids.get(p.agente_id, 99))
    falhas.sort(key=lambda i: ordem_ids.get(i, 99))
    return pareceres, falhas


def montar_mural(pareceres: list[Parecer]) -> dict[str, dict]:
    mural: dict[str, dict] = {}
    for p in pareceres:
        atritos = sorted(p.pontos_de_atrito, key=lambda a: _SEVERIDADE[a.severidade])[
            :3
        ]
        item: dict = {
            "pedido": p.pedido,
            "atritos": [
                {"etapa_id": a.etapa_id, "motivo": a.motivo, "severidade": a.severidade}
                for a in atritos
            ],
        }
        if isinstance(p, ParecerAluno):
            item |= {
                "barreiras_espaciais": p.barreiras_espaciais[:2],
                "alertas": [a.texto for a in p.alertas],
            }
        else:
            item |= {
                "riscos_de_ritmo": p.riscos_de_ritmo[:3],
                "minutos_estimados": p.minutos_estimados,
            }
        mural[p.agente_id] = item
    return mural


async def rodada_replica(
    llm: DeepSeekClient,
    *,
    mural: dict[str, dict],
    alunos: list[PerfilAluno],
    turma: PerfilTurma,
    restricoes: Restricoes,
    notificar: Notificar,
    ao_concluir_replica: Callable[[Replica, int, int], Awaitable[None]],
) -> tuple[list[Replica], list[str]]:
    perfis = {p.agente_id: p for p in alunos}
    await notificar(
        2,
        ORQUESTRADOR,
        "TODOS",
        "mural",
        f"{len(mural)} pedidos publicados ({', '.join(mural)})",
    )

    async def replicar(agente_id: str) -> tuple[str, Replica | Exception]:
        outros = {i: item for i, item in mural.items() if i != agente_id}

        def validar(r: ReplicaLLM) -> list[str]:
            para = [x.para for x in r.reacoes]
            faltam = sorted(set(outros) - set(para))
            sobram = sorted(set(para) - set(outros))
            repetidos = sorted({x for x in para if para.count(x) > 1})
            return [
                *([f"faltam reações para {faltam}"] if faltam else []),
                *([f"reações para ids fora do mural: {sobram}"] if sobram else []),
                *([f"mais de uma reação para {repetidos}"] if repetidos else []),
            ]

        if agente_id == TURMA:
            quem = f"o Agente Turma ({restricoes.alunos_sem_especificidade} alunos sem especificidade)"
            perfil = turma.model_dump(mode="json", exclude={"degradado"})
        else:
            quem = agente_id
            perfil = perfis[agente_id].model_dump(
                mode="json", exclude={"posicao", "degradado"}
            )
        usuario = "\n".join(
            [
                bloco("seu_perfil", perfil),
                bloco("seu_parecer", mural[agente_id]),
                bloco("restricoes", restricoes),
                bloco("mural", outros),
            ]
        )
        try:
            saida = await llm.gerar(
                ReplicaLLM,
                papel=f"r2:{agente_id}",
                sistema=carregar_prompt("replica", quem=quem),
                usuario=usuario,
                temperatura=0.35,
                validar=validar,
            )
            return agente_id, Replica(**saida.model_dump(), agente_id=agente_id)
        except Exception as e:  # noqa: BLE001
            return agente_id, e

    tarefas = [asyncio.create_task(replicar(i)) for i in mural]
    total = len(tarefas)
    replicas: list[Replica] = []
    falhas: list[str] = []
    try:
        for concluidos, pronta in enumerate(asyncio.as_completed(tarefas), 1):
            agente_id, resultado = await pronta
            if isinstance(resultado, Exception):
                falhas.append(agente_id)
                await notificar(
                    2,
                    agente_id,
                    ORQUESTRADOR,
                    "falha",
                    f"{type(resultado).__name__}: {resultado}",
                )
                continue
            replicas.append(resultado)
            for r in resultado.reacoes:
                await notificar(
                    2, agente_id, r.para, "reacao", f"{r.posicao}: {r.motivo}"
                )
            await notificar(
                2, agente_id, ORQUESTRADOR, "replica", resultado.pedido_revisado
            )
            await ao_concluir_replica(resultado, concluidos, total)
    finally:
        for t in tarefas:
            if not t.done():
                t.cancel()
        await asyncio.gather(*tarefas, return_exceptions=True)

    ordem = {k: idx for idx, k in enumerate(mural)}
    replicas.sort(key=lambda r: ordem.get(r.agente_id, 99))
    return replicas, falhas


def pares_em_conflito(replicas: list[Replica]) -> list[tuple[str, str]]:
    return sorted(
        {
            tuple(sorted((r.agente_id, x.para)))
            for r in replicas
            for x in r.reacoes
            if x.posicao == "conflita"
        }
    )


# --- 5. Orquestrador-Juiz (DeepSeek com raciocínio) + remanejamento validado -----------------


def validar_saida_juiz(
    s: SaidaJuiz,
    avaliados: list[str],
    restricoes: Restricoes,
    conflitos: list[tuple[str, str]],
    lacunas: dict[str, int] | None = None,
) -> list[str]:
    erros: list[str] = []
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
        erros += [
            f"etapa {e.etapa_id}: {v}"
            for v in violacoes(f"{e.titulo}. {e.descricao}", restricoes)
        ]

    micro = [m.agente_id for m in s.micro_adaptacoes]
    if faltam := sorted(set(avaliados) - set(micro)):
        erros.append(f"faltam micro_adaptacoes para {faltam}")
    if extras := sorted(set(micro) - set(avaliados)):
        erros.append(
            f"micro_adaptacoes para ids não avaliados {extras}; só valem {avaliados}"
        )
    if repetidos := sorted({m for m in micro if micro.count(m) > 1}):
        erros.append(f"mais de uma entrada de micro_adaptacoes para {repetidos}")

    pessoas = set(avaliados) | {TURMA}
    for i, a in enumerate(s.ajustes_dua):
        if ruins := sorted(set(a.etapa_ids) - validos):
            erros.append(
                f"ajustes_dua[{i}] cita etapas inexistentes {ruins}; o plano tem {ids_plano}"
            )
        if ruins := sorted(set(a.beneficiados) - pessoas):
            erros.append(f"ajustes_dua[{i}].beneficiados com ids inválidos {ruins}")
        erros += [f"ajustes_dua[{i}]: {v}" for v in violacoes(a.descricao, restricoes)]

    for m in s.micro_adaptacoes:
        for it in m.itens:
            if it.etapa_id not in validos:
                erros.append(
                    f"micro_adaptacoes de {m.agente_id} cita etapa inexistente '{it.etapa_id}'"
                )
            erros += [
                f"micro_adaptacoes de {m.agente_id}: {v}"
                for v in violacoes(it.acao, restricoes)
            ]
        esperadas = {f"L{i}" for i in range(1, (lacunas or {}).get(m.agente_id, 0) + 1)}
        tratadas = {x for it in m.itens for x in it.lacunas}
        if faltam := sorted(esperadas - tratadas):
            erros.append(
                f"micro_adaptacoes de {m.agente_id} não cobrem as lacunas {faltam} do perfil; "
                "liste cada id em `lacunas`"
            )
        if ruins := sorted(tratadas - esperadas):
            erros.append(
                f"micro_adaptacoes de {m.agente_id} citam lacunas inexistentes {ruins}; o perfil tem {sorted(esperadas)}"
            )

    gasto = sum(it.minutos_professor for m in s.micro_adaptacoes for it in m.itens)
    if gasto > restricoes.teto_minutos_professor:
        erros.append(
            f"micro-adaptações somam {gasto} min de professor; o teto é {restricoes.teto_minutos_professor}"
        )
    resolvidos = {frozenset(c.agentes) for c in s.conflitos_resolvidos}
    if faltam_conf := [list(p) for p in conflitos if frozenset(p) not in resolvidos]:
        erros.append(
            f"conflitos da réplica sem decisão em conflitos_resolvidos: {faltam_conf}"
        )
    for v in s.vetos:
        if v.origem not in pessoas | {RASCUNHO}:
            erros.append(
                f"veto com origem inválida '{v.origem}'; use um agente avaliado ou RASCUNHO"
            )
    return erros


def remanejar(
    saida: SaidaJuiz,
    sala: SalaConfirmada,
    campos: Campos,
    alunos: list[PerfilAluno],
    layout: Layout,
) -> Remanejamento:
    proposto, aceitos, descartados = sala_mod.aplicar_remanejamento(
        sala, campos, layout, saida.remanejamento, alunos
    )
    antes = sala_mod.vetores(alunos, layout, campos)
    media_antes, criticos_antes = sala_mod.resumo_atrito(antes)
    final, usou, motivo = proposto, False, ""
    if sala_mod.resumo_atrito(sala_mod.vetores(alunos, final, campos))[1]:
        reparado = sala_mod.reparar_criticos(sala, campos, alunos, final)
        if reparado != final:
            final, usou, motivo = (
                reparado,
                True,
                "aluno seguia em faixa crítica com cadeira livre melhor",
            )
    if (
        media_antes > 0
        and sala_mod.resumo_atrito(sala_mod.vetores(alunos, final, campos))[0]
        >= media_antes
    ):
        final, usou, motivo = (
            sala_mod.otimizar(sala, campos, alunos, layout),
            True,
            "a proposta inicial não reduziu o índice médio de atrito",
        )
    do_juiz = {m.id: m for m in aceitos}
    movimentos = [
        do_juiz[i]
        if i in do_juiz and do_juiz[i].para == p
        else Movimento(
            id=i,
            de=layout.get(i),
            para=p,
            motivo="Ajuste do otimizador espacial: cadeira livre de menor atrito.",
            origem="otimizador",
        )
        for i, p in final.items()
        if layout.get(i) != p
    ]
    depois = sala_mod.vetores(alunos, final, campos)
    media_depois, criticos_depois = sala_mod.resumo_atrito(depois)
    return Remanejamento(
        aceitos=movimentos,
        descartados=descartados,
        usou_otimizador=usou,
        motivo_otimizador=motivo,
        layout_antes=layout,
        layout_depois=final,
        vetores_antes=antes,
        vetores_depois=depois,
        atrito_medio_antes=media_antes,
        atrito_medio_depois=media_depois,
        criticos_antes=criticos_antes,
        criticos_depois=criticos_depois,
    )


async def julgar_aula(
    llm: DeepSeekClient,
    settings: Settings,
    *,
    alunos: list[PerfilAluno],
    restricoes: Restricoes,
    sala: SalaConfirmada,
    campos: Campos,
    layout: Layout,
    rascunho: Rascunho,
    conteudo_base_limpo: str,
    pareceres: list[Parecer],
    replicas: list[Replica],
    nao_avaliados: list[str],
    notificar: Notificar,
    roteiro_basico: str = "",
    plano_anterior: dict | None = None,
    ajustes_professor: str = "",
) -> tuple[SaidaJuiz, Remanejamento]:
    avaliados = [p.agente_id for p in pareceres if p.tipo == "aluno"]
    conflitos = pares_em_conflito(replicas)
    g = sala.grade
    candidatos_por_aluno = {
        p.agente_id: [
            {"posicao": pos, "atrito": a}
            for pos, a in sala_mod.candidatos(p, sala, campos, layout)
        ]
        for p in alunos
    }
    perfis = [
        p.model_dump(
            mode="json",
            include={
                "agente_id",
                "necessidades",
                "forcas",
                "cuidados",
                "requisitos_espaciais",
                "pesos_espaciais",
                "diretrizes_comunicacao",
            },
        )
        | {
            "lacunas": [
                {"id": f"L{i}", **lac.model_dump()}
                for i, lac in enumerate(p.lacunas, 1)
            ]
        }
        for p in alunos
        if p.agente_id in avaliados
    ]
    lacunas = {p.agente_id: len(p.lacunas) for p in alunos if p.agente_id in avaliados}
    sistema = carregar_prompt(
        "juiz",
        recursos=", ".join(restricoes.recursos),
        mediador="sim" if restricoes.mediador else "não",
        total_alunos=restricoes.total_alunos,
        total_cadeiras=restricoes.total_cadeiras,
        duracao=restricoes.duracao_min,
        avaliados=", ".join(avaliados) or "nenhum",
        teto=restricoes.teto_minutos_professor,
        conflitos="; ".join(" × ".join(p) for p in conflitos) or "nenhum",
        nao_avaliados=", ".join(nao_avaliados) or "nenhum",
    )
    usuario = "\n".join(
        [
            bloco("restricoes", restricoes),
            bloco("sala", sala_mod.render_texto(sala, layout)),
            bloco("formula_atrito", sala_mod.FORMULA),
            bloco(
                "campos_por_carteira",
                {
                    "exposicao_ruido": [
                        [
                            campos.exposicao_ruido[Pos(col=c, fila=f)]
                            for c in range(g.cols)
                        ]
                        for f in range(g.filas)
                    ],
                    "dist_quadro": [
                        [campos.dist_quadro[Pos(col=c, fila=f)] for c in range(g.cols)]
                        for f in range(g.filas)
                    ],
                },
            ),
            bloco("vetores_atuais", sala_mod.vetores(alunos, layout, campos)),
            bloco("candidatos", candidatos_por_aluno),
            bloco("perfis", perfis),
            bloco(
                "roteiro_basico_professor",
                roteiro_basico[:6000] if roteiro_basico else "",
            ),
            bloco(
                "conteudo_base_resumo",
                conteudo_base_limpo[:4000] if conteudo_base_limpo else "",
            ),
            bloco("rascunho", rascunho),
            bloco("plano_anterior", plano_anterior or ""),
            bloco("ajustes_professor", ajustes_professor),
            bloco("pareceres", pareceres),
            bloco("replicas", replicas),
        ]
    )
    await notificar(
        3,
        ORQUESTRADOR,
        "JUIZ",
        "dossie",
        f"{len(pareceres)} pareceres, {len(replicas)} réplicas, {len(conflitos)} conflito(s), "
        f"{restricoes.total_cadeiras} cadeiras confirmadas",
    )
    saida = await llm.gerar(
        SaidaJuiz,
        papel="juiz",
        sistema=sistema,
        usuario=usuario,
        modelo=settings.judge_model,
        raciocinio=settings.judge_reasoning_effort
        if settings.judge_reasoning
        else None,
        temperatura=0.2,
        max_tokens=16000,
        timeout=settings.judge_timeout_s,
        validar=lambda s: (
            validar_saida_juiz(s, avaliados, restricoes, conflitos, lacunas)
            + violacoes_de_inclusao(s.plano, restricoes)
        ),
        max_retries=3,
    )
    total = sum(e.minutos for e in saida.plano.etapas)
    await notificar(
        3,
        "JUIZ",
        "TODOS",
        "sintese",
        f"plano em DUA com {len(saida.plano.etapas)} etapas ({total} min) e {len(saida.ajustes_dua)} ajuste(s) universais",
    )
    for v in saida.vetos:
        await notificar(3, "JUIZ", v.origem, "veto", f"{v.sugestao} → {v.alternativa}")
    for m in saida.micro_adaptacoes:
        await notificar(
            3,
            "JUIZ",
            m.agente_id,
            "micro_adaptacao",
            "; ".join(it.acao for it in m.itens),
        )
    rem = remanejar(saida, sala, campos, alunos, layout)
    for m in rem.aceitos:
        emissor = "JUIZ" if m.origem == "juiz" else "OTIMIZADOR"
        await notificar(
            3, emissor, m.id, "remanejamento", f"{m.de} → {m.para}: {m.motivo}"
        )
    for d in rem.descartados:
        await notificar(
            3,
            ORQUESTRADOR,
            d.movimento.id,
            "aviso",
            f"assento {d.movimento.para} descartado: {d.erro}",
        )
    return saida, rem


# --- 6. Documento base para futura geração de slides -----------------------------------------


async def gerar_documento_slides(
    llm: DeepSeekClient,
    *,
    disciplina: str,
    assunto: str,
    serie: str,
    juiz: SaidaJuiz,
    conteudo_base_limpo: str,
    notificar: Notificar,
    roteiro_basico: str = "",
) -> DocumentoBaseSlides:
    etapas_validas = {e.etapa_id for e in juiz.plano.etapas}

    def validar(doc: DocumentoBaseSlidesLLM) -> list[str]:
        erros: list[str] = []
        numeros = [lam.numero for lam in doc.laminas]
        esperado = list(range(1, len(numeros) + 1))
        if numeros != esperado:
            erros.append(f"laminas.numero deve ser {esperado}; veio {numeros}")
        usadas = {lam.etapa_id for lam in doc.laminas}
        if invalidas := sorted(usadas - etapas_validas):
            erros.append(
                f"etapa_id inexistente nas lâminas: {invalidas}; use {sorted(etapas_validas)}"
            )
        if faltam := sorted(etapas_validas - usadas):
            erros.append(
                f"todas as etapas do plano devem ter ao menos 1 lâmina; faltam {faltam}"
            )
        dump = doc.model_dump_json()
        if m := _PROIBIDOS_SLIDE.search(dump):
            erros.append(
                f"os slides são universais e não podem citar pseudônimos nem diagnósticos ('{m.group(0)}')"
            )
        return erros

    await notificar(
        4,
        ORQUESTRADOR,
        "GERADOR_SLIDES",
        "briefing",
        "estruturando documento base para futura geração de slides a partir do plano e do conteúdo base",
    )
    usuario = "\n".join(
        [
            bloco("plano_aprovado", juiz.plano),
            bloco("ajustes_dua", juiz.ajustes_dua),
            bloco("metas_atividade", juiz.metas_atividade),
            bloco(
                "roteiro_basico_professor",
                roteiro_basico[:6000] if roteiro_basico else "",
            ),
            bloco(
                "conteudo_base_professor",
                conteudo_base_limpo[:20000] if conteudo_base_limpo else "",
            ),
        ]
    )
    saida = await llm.gerar(
        DocumentoBaseSlidesLLM,
        papel="slides_base",
        sistema=carregar_prompt(
            "slides_base", disciplina=disciplina, assunto=assunto, serie=serie
        ),
        usuario=usuario,
        temperatura=0.3,
        max_tokens=6500,
        validar=validar,
    )
    doc = DocumentoBaseSlides(
        **saida.model_dump(), disciplina=disciplina, assunto=assunto, serie=serie
    )
    await notificar(
        4,
        "GERADOR_SLIDES",
        "PROFESSOR",
        "slides",
        f"{len(doc.laminas)} lâminas estruturadas para futura geração de slides",
    )
    return doc
