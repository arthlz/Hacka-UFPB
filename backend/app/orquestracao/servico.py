"""Orquestrador assíncrono com persistência progressiva em SQLite e stream SSE em tempo real."""

import asyncio
import json
from time import perf_counter

from app.common import new_id, now
from app.config import Settings
from app.db.database import Database
from app.observability.logging import log_event
from app.privacy_gate.anonymizer import ensure_safe

from . import bncc as bncc_mod
from . import classroom as sala_mod
from .etapas import (
    gerar_documento_slides,
    julgar_aula,
    montar_mural,
    planejar_rascunho,
    resolver_bncc_aula,
    rodada_pareceres,
    rodada_replica,
)
from .llm import DeepSeekClient, FalhaLLM
from .schemas import (
    ANCORA,
    ORQUESTRADOR,
    TURMA,
    AulaOrquestrada,
    EventoAulaSSE,
    HabilidadeAula,
    MensagemOrquestracao,
    Parecer,
    Replica,
    StatusAula,
    TurmaOrquestrada,
)

TERMINAIS: set[StatusAula] = {"CONCLUIDA", "FALHOU"}


class OrquestracaoJobs:
    """Coordena execuções em segundo plano e notifica assinantes SSE a cada mensagem/etapa."""

    def __init__(self, db: Database, settings: Settings, client_factory=DeepSeekClient):
        self.db = db
        self.settings = settings
        self.client_factory = client_factory
        self.running: dict[str, asyncio.Task] = {}
        self.changed = asyncio.Condition()

    def iniciar(
        self, aula_id: str, turma: TurmaOrquestrada, conteudo_base_limpo: str
    ) -> None:
        tarefa = asyncio.create_task(
            self._executar_seguro(aula_id, turma, conteudo_base_limpo)
        )
        self.running[aula_id] = tarefa
        tarefa.add_done_callback(lambda _: self.running.pop(aula_id, None))

    async def parar(self) -> None:
        tarefas = list(self.running.values())
        for t in tarefas:
            t.cancel()
        await asyncio.gather(*tarefas, return_exceptions=True)

    async def cancelar(self, aula_id: str) -> None:
        tarefa = self.running.pop(aula_id, None)
        if tarefa and not tarefa.done():
            tarefa.cancel()
            await asyncio.gather(tarefa, return_exceptions=True)

    async def recuperar(self) -> None:
        async with self.db.connection() as conn:
            rows = await conn.execute_fetchall(
                "SELECT id, body FROM aulas_orquestradas WHERE status NOT IN ('CONCLUIDA', 'FALHOU')"
            )
        for aula_id, raw in rows:
            aula = AulaOrquestrada.model_validate_json(raw)
            aula.status = "FALHOU"
            aula.erro = (
                "Servidor reiniciado durante a orquestração. Inicie uma nova execução."
            )
            aula.finalizado_em = now()
            await self._gravar_evento(
                aula,
                tipo="FALHOU",
                resumo=aula.erro,
            )

    async def _gravar_evento(
        self,
        aula: AulaOrquestrada,
        *,
        tipo: str,
        resumo: str,
        agente: str | None = None,
    ) -> None:
        evento = EventoAulaSSE(
            event_id=new_id("oevt"),
            aula_id=aula.id,
            tipo=tipo,
            status=aula.status,
            progresso_pct=aula.progresso_pct,
            resumo=resumo[:300],
            agente=agente,
            emitido_em=now(),
        )
        aula_json = aula.model_dump_json()
        ensure_safe(aula_json)
        async with self.changed:
            async with self.db.connection() as conn:
                await conn.execute("BEGIN IMMEDIATE")
                await conn.execute(
                    "UPDATE aulas_orquestradas SET status=?, body=? WHERE id=?",
                    (aula.status, aula_json, aula.id),
                )
                await conn.execute(
                    "INSERT INTO aula_eventos(id, aula_id, body) VALUES(?, ?, ?)",
                    (evento.event_id, aula.id, evento.model_dump_json()),
                )
            self.changed.notify_all()
        log_event(
            "orquestracao.evento",
            aula_id=aula.id,
            status=aula.status,
            tipo=tipo,
            progresso_pct=aula.progresso_pct,
            agente=agente,
        )

    async def stream(self, aula_id: str, cursor: int = 0):
        while True:
            async with self.changed:
                async with self.db.connection() as conn:
                    rows = await conn.execute_fetchall(
                        "SELECT seq, body FROM aula_eventos WHERE aula_id=? AND seq>? ORDER BY seq",
                        (aula_id, cursor),
                    )
                    estado = await conn.execute_fetchall(
                        "SELECT status FROM aulas_orquestradas WHERE id=?", (aula_id,)
                    )
                if not estado:
                    return
                status_atual = estado[0][0]
                if not rows and status_atual not in TERMINAIS:
                    try:
                        await asyncio.wait_for(self.changed.wait(), timeout=15)
                        continue
                    except TimeoutError:
                        pass
            for seq, body in rows:
                ev = json.loads(body)
                cursor = seq
                yield f"id: {ev['event_id']}\nevent: {ev['tipo']}\ndata: {body}\n\n"
                if ev["status"] in TERMINAIS and ev["tipo"] in ("CONCLUIDA", "FALHOU"):
                    return
            if not rows:
                if status_atual in TERMINAIS:
                    return
                yield ": ping\n\n"

    async def _plano_da_aula_base(self, aula: AulaOrquestrada) -> dict | None:
        """Plano já entregue, quando esta aula é um pedido de ajuste do professor."""
        if not aula.aula_base_id:
            return None
        async with self.db.connection() as conn:
            rows = await conn.execute_fetchall(
                "SELECT body FROM aulas_orquestradas WHERE id=?", (aula.aula_base_id,)
            )
        if not rows:
            return None
        base = AulaOrquestrada.model_validate_json(rows[0][0])
        if not base.juiz:
            return None
        return base.juiz.plano.model_dump(mode="json")

    async def _executar_seguro(
        self, aula_id: str, turma: TurmaOrquestrada, conteudo_base_limpo: str
    ) -> None:
        async with self.db.connection() as conn:
            rows = await conn.execute_fetchall(
                "SELECT body FROM aulas_orquestradas WHERE id=?", (aula_id,)
            )
        if not rows:
            return
        aula = AulaOrquestrada.model_validate_json(rows[0][0])
        llm = self.client_factory(self.settings)
        inicio_total = perf_counter()

        def sincronizar_custos() -> None:
            aula.chamadas = list(llm.chamadas)
            aula.custo_total_usd = llm.custo_total_usd
            aula.custo_total_brl = round(
                llm.custo_total_usd * self.settings.llm_usd_to_brl, 4
            )

        async def notificar(
            rodada: int, de: str, para: str, tipo: str, resumo: str
        ) -> None:
            msg = MensagemOrquestracao(
                seq=len(aula.mensagens) + 1,
                rodada=rodada,
                de=de,
                para=para,
                tipo=tipo,
                resumo=" ".join(resumo.split())[:300],
                t_ms=llm.agora_ms(),
            )
            aula.mensagens.append(msg)
            sincronizar_custos()
            await self._gravar_evento(
                aula,
                tipo="MENSAGEM",
                resumo=f"{de} → {para}: {msg.resumo}",
                agente=de,
            )

        try:
            campos = sala_mod.calcular_campos(turma.sala, turma.turma.nivel_ruido_base)
            layout = {p.agente_id: p.posicao for p in turma.alunos if p.posicao} | (
                {ANCORA: turma.sala.ancora} if turma.sala.ancora else {}
            )
            vetores = {
                v.agente_id: v for v in sala_mod.vetores(turma.alunos, layout, campos)
            }
            sala_txt = sala_mod.render_texto(turma.sala, layout)

            plano_anterior = await self._plano_da_aula_base(aula)

            # Etapa 1: BNCC + Rascunho do Planejador (com capítulo/conteúdo base, se houver)
            t = perf_counter()
            aula.status = "PLANEJANDO_RASCUNHO"
            aula.progresso_pct = 10
            await self._gravar_evento(
                aula,
                tipo="STATUS",
                resumo="Planejador escrevendo a primeira versão da aula.",
            )
            await notificar(
                0,
                ORQUESTRADOR,
                "PLANEJADOR",
                "briefing",
                f"{aula.disciplina} · {aula.assunto}"
                + (
                    " · com conteúdo base do livro" if aula.possui_conteudo_base else ""
                ),
            )
            aula.habilidades_bncc, aula.suposicoes_bncc = await resolver_bncc_aula(
                llm,
                aula.disciplina,
                aula.assunto,
                turma.turma.serie,
                escolhidas=aula.habilidades_escolhidas,
            )
            aula.habilidades_detalhe = [
                HabilidadeAula(**d)
                for d in bncc_mod.detalhes(aula.disciplina, aula.habilidades_bncc)
            ]
            aula.rascunho = await planejar_rascunho(
                llm,
                disciplina=aula.disciplina,
                assunto=aula.assunto,
                turma=turma.turma,
                restricoes=aula.restricoes,
                habilidades_bncc=aula.habilidades_bncc,
                conteudo_base_limpo=conteudo_base_limpo,
                roteiro_basico=aula.roteiro_basico,
            )
            aula.etapas_ms["planejador"] = round((perf_counter() - t) * 1000, 1)
            aula.progresso_pct = 25
            sincronizar_custos()
            await notificar(
                0,
                "PLANEJADOR",
                ORQUESTRADOR,
                "rascunho",
                " | ".join(
                    f"{e.etapa_id} {e.titulo} ({e.minutos} min)"
                    for e in aula.rascunho.etapas
                ),
            )
            await self._gravar_evento(
                aula,
                tipo="RASCUNHO_PRONTO",
                resumo=f"Primeira versão pronta, com {len(aula.rascunho.etapas)} etapas.",
            )

            # Etapa 2: Rodada 1 — Agentes-Aluno + Agente Turma em paralelo
            t = perf_counter()
            aula.status = "RODADA_1_PARECERES"
            aula.progresso_pct = 30
            await self._gravar_evento(
                aula,
                tipo="STATUS",
                resumo="Cada agente está lendo a primeira versão da aula ao mesmo tempo.",
            )

            async def ao_parecer(p: Parecer, concluidos: int, total: int) -> None:
                if all(x.agente_id != p.agente_id for x in aula.pareceres):
                    aula.pareceres.append(p)
                aula.progresso_pct = 30 + (22 * concluidos) // max(1, total)
                sincronizar_custos()
                await self._gravar_evento(
                    aula,
                    tipo="AGENTE_PARECER",
                    resumo=f"{p.agente_id} concluiu a leitura da aula.",
                    agente=p.agente_id,
                )

            aula.pareceres, aula.nao_avaliados = await rodada_pareceres(
                llm,
                alunos=turma.alunos,
                turma=turma.turma,
                habilidades_bncc=aula.habilidades_bncc,
                restricoes=aula.restricoes,
                rascunho=aula.rascunho,
                sala_txt=sala_txt,
                vetores=vetores,
                notificar=notificar,
                ao_concluir_parecer=ao_parecer,
            )
            aula.etapas_ms["rodada_1"] = round((perf_counter() - t) * 1000, 1)
            if TURMA in aula.nao_avaliados:
                aula.degradado = True
                aula.avisos.append(
                    "O Agente Turma falhou nesta execução; síntese em modo degradado."
                )
            if not aula.pareceres:
                raise FalhaLLM("Nenhum agente concluiu a avaliação da aula.")

            # Etapa 3: Rodada 2 — Mural de comunicação e réplica entre os agentes
            aula.mural = montar_mural(aula.pareceres)
            if aula.rodadas >= 2 and len(aula.pareceres) >= 2:
                t = perf_counter()
                aula.status = "RODADA_2_MURAL"
                aula.progresso_pct = 55
                await self._gravar_evento(
                    aula,
                    tipo="MURAL_PUBLICADO",
                    resumo="Mural aberto: agentes reagindo aos pedidos uns dos outros.",
                )

                async def ao_replica(rep: Replica, concluidos: int, total: int) -> None:
                    if all(x.agente_id != rep.agente_id for x in aula.replicas):
                        aula.replicas.append(rep)
                    aula.progresso_pct = 55 + (15 * concluidos) // max(1, total)
                    sincronizar_custos()
                    await self._gravar_evento(
                        aula,
                        tipo="AGENTE_REPLICA",
                        resumo=f"{rep.agente_id} respondeu aos colegas no mural.",
                        agente=rep.agente_id,
                    )

                aula.replicas, sem_replica = await rodada_replica(
                    llm,
                    mural=aula.mural,
                    alunos=turma.alunos,
                    turma=turma.turma,
                    restricoes=aula.restricoes,
                    notificar=notificar,
                    ao_concluir_replica=ao_replica,
                )
                if sem_replica:
                    aula.avisos.append(f"Sem réplica de: {', '.join(sem_replica)}.")
                aula.etapas_ms["rodada_2"] = round((perf_counter() - t) * 1000, 1)

            # Etapa 4: Orquestrador-Juiz (DeepSeek com raciocínio) + recálculo espacial
            t = perf_counter()
            aula.status = "ORQUESTRADOR_JUIZ"
            aula.progresso_pct = 72
            await self._gravar_evento(
                aula,
                tipo="STATUS",
                resumo="Orquestrador-Juiz arbitrando conflitos, restrições da sala e assentos.",
            )
            aula.juiz, aula.remanejamento = await julgar_aula(
                llm,
                self.settings,
                alunos=turma.alunos,
                restricoes=aula.restricoes,
                sala=turma.sala,
                campos=campos,
                layout=layout,
                rascunho=aula.rascunho,
                conteudo_base_limpo=conteudo_base_limpo,
                pareceres=aula.pareceres,
                replicas=aula.replicas,
                nao_avaliados=aula.nao_avaliados,
                notificar=notificar,
                roteiro_basico=aula.roteiro_basico,
                plano_anterior=plano_anterior,
                ajustes_professor=aula.ajustes_professor,
            )
            aula.etapas_ms["juiz"] = round((perf_counter() - t) * 1000, 1)
            aula.progresso_pct = 88
            sincronizar_custos()
            await self._gravar_evento(
                aula,
                tipo="JUIZ_PRONTO",
                resumo="Plano final, adaptações e mapa da sala validados.",
            )

            # Etapa 5: Documento base para futura geração de slides
            t = perf_counter()
            aula.status = "GERANDO_SLIDES_BASE"
            aula.progresso_pct = 90
            await self._gravar_evento(
                aula,
                tipo="STATUS",
                resumo="Gerando o documento base estruturado para futura geração de slides.",
            )
            try:
                aula.documento_slides = await gerar_documento_slides(
                    llm,
                    disciplina=aula.disciplina,
                    assunto=aula.assunto,
                    serie=turma.turma.serie,
                    juiz=aula.juiz,
                    conteudo_base_limpo=conteudo_base_limpo,
                    notificar=notificar,
                    roteiro_basico=aula.roteiro_basico,
                )
                aula.etapas_ms["slides_base"] = round((perf_counter() - t) * 1000, 1)
                await self._gravar_evento(
                    aula,
                    tipo="SLIDES_PRONTOS",
                    resumo=f"Documento base de slides pronto ({len(aula.documento_slides.laminas)} lâminas).",
                )
            except FalhaLLM as e:
                aula.avisos.append(
                    f"O plano foi concluído, mas o documento base de slides falhou ({e})."
                )

            aula.etapas_ms["total"] = round((perf_counter() - inicio_total) * 1000, 1)
            aula.status = "CONCLUIDA"
            aula.progresso_pct = 100
            aula.finalizado_em = now()
            sincronizar_custos()
            await self._gravar_evento(
                aula,
                tipo="CONCLUIDA",
                resumo="Orquestração concluída.",
            )
        except asyncio.CancelledError:
            aula.status = "FALHOU"
            aula.erro = "Execução cancelada."
            aula.finalizado_em = now()
            sincronizar_custos()
            await self._gravar_evento(aula, tipo="FALHOU", resumo=aula.erro)
            raise
        except Exception as e:  # noqa: BLE001
            aula.etapas_ms["total"] = round((perf_counter() - inicio_total) * 1000, 1)
            aula.status = "FALHOU"
            aula.progresso_pct = 100
            aula.erro = (
                str(e)
                if isinstance(e, FalhaLLM)
                else "A orquestração falhou. Tente novamente."
            )
            aula.finalizado_em = now()
            sincronizar_custos()
            await self._gravar_evento(aula, tipo="FALHOU", resumo=aula.erro)
