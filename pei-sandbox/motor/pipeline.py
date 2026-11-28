"""Orquestrador: encadeia os agentes, registra quem fala com quem e mede cada etapa.

entrada do professor → pseudonimização → [Estruturador ‖ Visão] → motor espacial → Planejador
→ rodada 1 (N agentes-aluno ‖ Agente Turma) → rodada 2 (réplica pelo mural) → Orquestrador-Juiz
"""

import asyncio
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from time import perf_counter

from . import classroom as sala_mod
from .agents import rodada_pareceres, rodada_replica
from .config import Config
from .judge import julgar
from .llm import LLM, FalhaLLM, VazamentoDados
from .planner import planejar
from .privacy import partes_protegidas, pseudonimizar
from .room_vision import ler_sala, sala_de
from .schemas import (
    ANCORA,
    ORQUESTRADOR,
    TURMA,
    EntradaProfessor,
    Estrutura,
    Grade,
    LeituraSala,
    Mensagem,
    Restricoes,
    Run,
)
from .structurer import estruturar_aluno, estruturar_turma, perfil_minimo, turma_padrao


@dataclass
class Opcoes:
    rodadas: int = 2
    sem_imagem: bool = False
    alunos: set[str] | None = None  # subconjunto de pseudônimos (N variável nos testes)
    forcar_falha: set[str] = field(default_factory=set)


class Orquestrador:
    def __init__(self, cfg: Config, llm: LLM, on_mensagem: Callable[[Mensagem], None] | None = None):
        self.cfg, self.llm, self.on_mensagem = cfg, llm, on_mensagem
        self.mensagens: list[Mensagem] = []

    def emitir(self, rodada: int, de: str, para: str, tipo: str, resumo: str) -> None:
        m = Mensagem(seq=len(self.mensagens) + 1, rodada=rodada, de=de, para=para, tipo=tipo,
                     resumo=" ".join(resumo.split()), t_ms=self.llm.agora_ms())
        self.mensagens.append(m)
        if self.on_mensagem:
            self.on_mensagem(m)

    async def executar(self, entrada: EntradaProfessor, pasta_caso: Path, opcoes: Opcoes | None = None) -> Run:
        cfg, llm, emitir, opcoes = self.cfg, self.llm, self.emitir, opcoes or Opcoes()
        inicio, marcos = perf_counter(), {}
        marcar = lambda nome, t: marcos.__setitem__(nome, round((perf_counter() - t) * 1000, 1))
        avisos: list[str] = []

        # Pseudonimização: nada com nome real sai daqui; o cliente LLM ainda recusa se escapar algo.
        nomes = {a.nome: f"ALUNO_{i:02d}" for i, a in enumerate(entrada.alunos, 1)}
        llm.protegidos = partes_protegidas(nomes)
        llm.forcar_falha = set(opcoes.forcar_falha)
        pseudo = lambda texto: pseudonimizar(texto, nomes)
        selecionados = [
            (alias, pseudo(a.descricao), (a.marcador or f"A{i}").strip().upper())
            for i, (a, alias) in enumerate(zip(entrada.alunos, nomes.values()), 1)
            if opcoes.alunos is None or alias in opcoes.alunos
        ]
        desc_turma = pseudo(f"Descrição geral: {entrada.turma.descricao_geral}\nDinâmica da sala: {entrada.turma.dinamica}")
        desc_sala = pseudo(entrada.sala.descricao)
        imagens = [] if opcoes.sem_imagem else [pasta_caso / p for p in entrada.sala.imagens]
        emitir(0, "PROFESSOR", ORQUESTRADOR, "briefing",
               f"{entrada.disciplina} · {entrada.assunto} · {len(selecionados)} aluno(s) com especificidade · "
               f"{len(imagens)} imagem(ns) da sala · nomes trocados por pseudônimos")

        # Preparação em paralelo: perfis (A1) e leitura da sala (A2).
        t = perf_counter()
        emitir(0, ORQUESTRADOR, "ESTRUTURADOR", "briefing", f"{len(selecionados)} descrição(ões) de aluno + turma")
        emitir(0, ORQUESTRADOR, "VISAO", "briefing", f"{len(imagens)} imagem(ns) + descrição da sala")
        leitura_t = ler_sala(llm, imagens, desc_sala) if imagens or desc_sala else asyncio.sleep(0)
        res_turma, res_sala, *res_alunos = await asyncio.gather(
            estruturar_turma(llm, entrada.disciplina, entrada.assunto, desc_turma),
            leitura_t,
            *(estruturar_aluno(llm, alias, desc) for alias, desc, _ in selecionados),
            return_exceptions=True,
        )
        if vazou := next((r for r in (res_turma, res_sala, *res_alunos) if isinstance(r, VazamentoDados)), None):
            raise vazou
        if isinstance(res_turma, BaseException):
            turma = turma_padrao(entrada.disciplina, entrada.assunto, desc_turma)
            avisos.append(f"Estruturador da turma falhou ({type(res_turma).__name__}); usando valores típicos.")
        else:
            turma = res_turma
        emitir(0, "ESTRUTURADOR", ORQUESTRADOR, "perfil",
               f"TURMA: {turma.serie}, {turma.total_alunos} alunos, {turma.duracao_min} min, recursos {turma.recursos}, "
               f"mediador={'sim' if turma.mediador else 'não'}")
        alunos = []
        for (alias, desc, _), r in zip(selecionados, res_alunos):
            if isinstance(r, BaseException):
                avisos.append(f"Estruturador falhou para {alias} ({type(r).__name__}); perfil mínimo.")
                r = perfil_minimo(alias, desc)
            alunos.append(r)
            emitir(0, "ESTRUTURADOR", ORQUESTRADOR, "perfil",
                   f"{alias}: {', '.join(r.necessidades) or 'perfil mínimo'} · visão {r.pesos_espaciais.visao} · "
                   f"ruído {r.pesos_espaciais.sens_ruido}")

        if isinstance(res_sala, LeituraSala):
            leitura, origem = res_sala, "foto" if imagens else "texto"
        else:
            leitura, origem = self._sala_reserva(pasta_caso), "preset"
            avisos.append(f"Leitura da sala falhou ({type(res_sala).__name__}); usando a sala de referência do caso."
                          if isinstance(res_sala, BaseException) else
                          "Sem imagem nem descrição da sala; usando a sala de referência do caso.")
        sala = sala_de(leitura, origem)
        lidos = {m.marcador.strip().upper(): m.posicao for m in leitura.marcadores}
        for (alias, _, marcador), perfil in zip(selecionados, alunos):
            perfil.posicao = lidos.get(marcador)
            if perfil.posicao is None:
                avisos.append(f"{alias}: marcador {marcador} não encontrado na sala; entra sem posição.")
        marcadores_alunos = {m for _, _, m in selecionados}
        if sobras := sorted(set(lidos) - marcadores_alunos):
            avisos.append(f"Marcador(es) {', '.join(sobras)} na sala sem agente nesta execução: ignorado(s).")
        emitir(0, "VISAO", ORQUESTRADOR, "sala",
               f"grade {sala.grade.cols}x{sala.grade.filas} ({origem}, confiança {leitura.confianca}), "
               f"{len(sala.estruturas)} estrutura(s), marcadores {sorted(lidos)}, âncora {sala.ancora}")
        marcar("preparacao", t)

        restricoes = Restricoes(
            total_alunos=turma.total_alunos,
            alunos_sem_especificidade=max(0, turma.total_alunos - len(alunos)),
            duracao_min=turma.duracao_min,
            recursos=turma.recursos,
            mediador=turma.mediador,
            nivel_ruido_base=turma.nivel_ruido_base,
            teto_minutos_professor=cfg.teto_minutos_professor,
        )
        campos = sala_mod.calcular_campos(sala, turma.nivel_ruido_base)
        layout = {p.agente_id: p.posicao for p in alunos if p.posicao} | ({ANCORA: sala.ancora} if sala.ancora else {})
        vetores = {v.agente_id: v for v in sala_mod.vetores(alunos, layout, campos)}
        sala_txt = sala_mod.render_texto(sala, layout)
        run = Run(
            run_id=datetime.now().strftime("%Y%m%d-%H%M%S"),
            criado_em=datetime.now().astimezone().isoformat(timespec="seconds"),
            modelos={"rapido": cfg.fast_model, "visao": cfg.vision_model, "juiz": cfg.judge_model,
                     "juiz_raciocinio": cfg.judge_reasoning_effort if cfg.judge_reasoning else "desligado",
                     "fallback": cfg.fallback_model},
            disciplina=entrada.disciplina, assunto=entrada.assunto, leitura_sala=leitura, sala=sala,
            turma=turma, alunos=alunos, restricoes=restricoes, avisos=avisos, degradado=turma.degradado,
        )
        try:
            t = perf_counter()
            emitir(0, ORQUESTRADOR, "PLANEJADOR", "briefing",
                   f"{turma.componente} · {turma.assunto} · {restricoes.duracao_min} min · recursos {restricoes.recursos}")
            run.rascunho = await planejar(llm, turma, restricoes)
            emitir(0, "PLANEJADOR", ORQUESTRADOR, "rascunho",
                   " | ".join(f"{e.etapa_id} {e.titulo} ({e.minutos} min)" for e in run.rascunho.etapas))
            marcar("planejador", t)

            t = perf_counter()
            run.pareceres, run.nao_avaliados = await rodada_pareceres(
                llm, alunos, turma, restricoes, run.rascunho, sala_txt, vetores, emitir)
            marcar("rodada_1", t)
            if TURMA in run.nao_avaliados:
                run.degradado = True
                avisos.append("Agente Turma não respondeu: execução degradada.")
            if not run.pareceres:
                raise FalhaLLM("nenhum agente concluiu a rodada 1")

            if opcoes.rodadas >= 2 and len(run.pareceres) >= 2:
                t = perf_counter()
                run.replicas, sem_replica = await rodada_replica(llm, run.pareceres, alunos, turma, restricoes, emitir)
                if sem_replica:
                    avisos.append(f"Sem réplica de {', '.join(sem_replica)}.")
                marcar("rodada_2", t)

            t = perf_counter()
            run.juiz, run.remanejamento = await julgar(
                llm, cfg, alunos=alunos, restricoes=restricoes, sala=sala, campos=campos, layout=layout,
                rascunho=run.rascunho, pareceres=run.pareceres, replicas=run.replicas,
                nao_avaliados=run.nao_avaliados, emitir=emitir)
            marcar("juiz", t)
        except FalhaLLM as e:
            run.erro = str(e)
            emitir(3, ORQUESTRADOR, "PROFESSOR", "falha", run.erro)
        marcar("total", inicio)
        run.etapas_ms, run.mensagens, run.chamadas = marcos, self.mensagens, llm.chamadas
        return run

    @staticmethod
    def _sala_reserva(pasta_caso: Path) -> LeituraSala:
        arquivo = pasta_caso / "sala_referencia.json"
        if arquivo.exists():
            return LeituraSala.model_validate_json(arquivo.read_text(encoding="utf-8"))
        return LeituraSala(grade=Grade(cols=6, filas=6), estruturas=[Estrutura(tipo="quadro", parede="frente")],
                           confianca="baixa", observacoes=["sala padrão: sem imagem, descrição nem referência"])
