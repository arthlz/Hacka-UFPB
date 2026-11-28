"""Relatório de terminal do smoke test: o que cada agente disse, a quem, e o que o Juiz decidiu."""

from .classroom import FORMULA, render_texto
from .schemas import Mensagem, ParecerAluno, ParecerTurma, Run

LARGURA = 112
_FAIXA = {"viavel": "viável", "atencao": "atenção", "critico": "CRÍTICO"}


def _corta(texto: str, n: int) -> str:
    texto = " ".join(str(texto).split())
    return texto if len(texto) <= n else texto[: n - 1] + "…"


def _titulo(texto: str) -> None:
    print(f"\n{'═' * LARGURA}\n{texto}\n{'═' * LARGURA}")


def imprimir_mensagem(m: Mensagem) -> None:
    print(f"[{m.t_ms / 1000:6.1f}s] R{m.rodada} {m.de:>12} → {m.para:<12} {m.tipo:<15} {_corta(m.resumo, LARGURA - 52)}")


def _lado_a_lado(esq: list[str], dir_: list[str], largura: int = 54) -> None:
    for a, b in zip(esq, dir_):
        print(f"{a:<{largura}}{b}")


def imprimir_run(run: Run, oraculo: dict | None = None) -> None:
    _titulo(f"1. ENTRADA E PREPARAÇÃO · {run.disciplina} · {run.assunto}")
    t = run.turma
    print(f"Turma: {t.serie} · {t.total_alunos} alunos · {t.duracao_min} min · ritmo {t.ritmo} · ruído base {t.nivel_ruido_base}")
    print(f"Recursos: {', '.join(t.recursos)} · mediador: {'sim' if t.mediador else 'não'} · BNCC: {', '.join(t.habilidades_bncc)}")
    for s in t.suposicoes:
        print(f"  suposição: {_corta(s, LARGURA - 14)}")
    for a in run.alunos:
        req = [k for k, v in a.requisitos_espaciais.model_dump().items() if v]
        print(f"{a.agente_id}: {', '.join(a.necessidades) or '—'} · pesos visão {a.pesos_espaciais.visao} / ruído "
              f"{a.pesos_espaciais.sens_ruido} · requisitos {req or '—'} · posição {a.posicao}{' · PERFIL MÍNIMO' if a.degradado else ''}")
    leitura = run.leitura_sala
    print(f"Sala: {run.sala.grade.cols}x{run.sala.grade.filas} · origem {run.sala.origem_layout} · confiança "
          f"{leitura.confianca if leitura else '—'}")
    for o in (leitura.observacoes if leitura else []):
        print(f"  visão: {_corta(o, LARGURA - 10)}")
    for aviso in run.avisos:
        print(f"  AVISO: {_corta(aviso, LARGURA - 9)}")

    if run.rascunho:
        _titulo("2. RASCUNHO DO PLANEJADOR (o plano padrão que os agentes vão criticar)")
        print(f"Objetivo: {run.rascunho.objetivo}")
        for e in run.rascunho.etapas:
            print(f"  {e.etapa_id} · {e.minutos:>2} min · {e.titulo} [{', '.join(e.recursos)}]")
            print(f"       material: {_corta(e.material, LARGURA - 18)}")

    _titulo("3. RODADA 1 · PARECERES (em paralelo)")
    lat = {c.papel.split(":", 1)[1]: c for c in run.chamadas if c.papel.startswith("r1:")}
    for p in run.pareceres:
        c = lat.get(p.agente_id)
        extra = f" · tentativas {c.tentativas}" if c and c.tentativas > 1 else ""
        print(f"\n▶ {p.agente_id} ({c.latencia_ms / 1000:.1f}s{extra})" if c else f"\n▶ {p.agente_id}")
        if isinstance(p, ParecerAluno):
            print(f"  lacuna mobilizada: {_corta(p.lacuna_mobilizada, LARGURA - 22)}")
            print(f"  fala espacial: \"{_corta(p.fala_espacial, LARGURA - 20)}\"")
            print(f"  alertas: {' | '.join(a.texto for a in p.alertas) or '—'}")
        if isinstance(p, ParecerTurma):
            print(f"  tempo real estimado: {p.minutos_estimados} min · riscos: {_corta('; '.join(p.riscos_de_ritmo), LARGURA - 40)}")
        for a in p.pontos_de_atrito:
            print(f"  [{a.severidade:>5}] {a.etapa_id} \"{_corta(a.trecho_exato, 46)}\" → {_corta(a.motivo, LARGURA - 66)}")
        print(f"  PEDIDO: {_corta(p.pedido, LARGURA - 10)}")
    if run.nao_avaliados:
        print(f"\nNão avaliados (falharam): {', '.join(run.nao_avaliados)}")

    if run.replicas:
        _titulo("4. RODADA 2 · RÉPLICA PELO MURAL (linha reage ao pedido da coluna)")
        ids = [r.agente_id for r in run.replicas]
        colunas = sorted({x.para for r in run.replicas for x in r.reacoes} | set(ids))
        print(" " * 12 + "".join(f"{c:>13}" for c in colunas))
        for r in run.replicas:
            pos = {x.para: x.posicao for x in r.reacoes}
            print(f"{r.agente_id:>12}" + "".join(f"{('—' if c == r.agente_id else pos.get(c, '?')):>13}" for c in colunas))
        for r in run.replicas:
            for x in r.reacoes:
                if x.posicao == "conflita":
                    print(f"\n  ✕ {r.agente_id} × {x.para}: {_corta(x.motivo, LARGURA - 24)}")
                    print(f"    proposta: {_corta(x.proposta, LARGURA - 16)}")
        print()
        for r in run.replicas:
            print(f"  pedido revisado de {r.agente_id}: {_corta(r.pedido_revisado, LARGURA - 34)}")

    if run.juiz:
        j = run.juiz
        _titulo("5. ORQUESTRADOR-JUIZ · PLANO FINAL")
        print(f"Objetivo: {j.plano.objetivo}")
        for e in j.plano.etapas:
            print(f"  {e.etapa_id} · {e.minutos:>2} min · {e.titulo} [{', '.join(e.recursos)}]")
            print(f"       {_corta(e.descricao, LARGURA - 8)}")
        print(f"  total: {sum(e.minutos for e in j.plano.etapas)} de {run.restricoes.duracao_min} min")
        print("\nAjustes DUA (beneficiam vários):")
        for a in j.ajustes_dua:
            print(f"  • {_corta(a.descricao, LARGURA - 30)} → {', '.join(a.beneficiados)}")
        print("\nMicro-adaptações:")
        for m in j.micro_adaptacoes:
            print(f"  {m.agente_id}:")
            for it in m.itens:
                print(f"    - [{it.etapa_id}, {it.minutos_professor} min] {_corta(it.acao, LARGURA - 24)}")
        print("\nConflitos resolvidos:")
        for c in j.conflitos_resolvidos:
            print(f"  {' × '.join(c.agentes)} ({_corta(c.tema, 40)}): {_corta(c.decisao, LARGURA - 50)}")
        print("\nVetos:")
        for v in j.vetos:
            print(f"  ✕ [{v.origem}] {_corta(v.sugestao, 50)} — viola {v.restricao_violada}")
            print(f"     alternativa: {_corta(v.alternativa, LARGURA - 19)}")
        print(f"\nMetas das atividades: {' | '.join(j.metas_atividade)}")

    if run.remanejamento:
        r = run.remanejamento
        _titulo("6. SALA · LAYOUT ORIGINAL × PROPOSTA DO ORQUESTRADOR-JUIZ")
        g = run.sala.grade.filas + 3
        antes = render_texto(run.sala, r.layout_antes).splitlines()
        depois = render_texto(run.sala, r.layout_depois).splitlines()
        _lado_a_lado(["ORIGINAL", *antes[:g]], ["PROPOSTA", *depois[:g]])
        for linha in depois[g:]:
            print(linha)
        print(f"\n{FORMULA}")
        va, vd = {v.agente_id: v for v in r.vetores_antes}, {v.agente_id: v for v in r.vetores_depois}
        print(f"\n{'aluno':<10}{'carteira':>16}{'dist. quadro':>16}{'ruído':>14}{'âncora':>10}   {'atrito':<24}")
        for i in sorted(vd):
            a, d = va.get(i), vd[i]
            pos = f"{a.posicao if a else '—'}→{d.posicao}"
            dq = f"{a.dist_quadro if a else '—'}→{d.dist_quadro}"
            ru = f"{a.exposicao_ruido if a else '—'}→{d.exposicao_ruido}"
            an = f"{'s' if a and a.ancora_adjacente else 'n'}→{'s' if d.ancora_adjacente else 'n'}"
            at = f"{a.atrito if a else '—'} {_FAIXA[a.faixa] if a else ''} → {d.atrito} {_FAIXA[d.faixa]}"
            print(f"{i:<10}{pos:>16}{dq:>16}{ru:>14}{an:>10}   {at:<24}")
        print(f"\nÍndice médio de atrito: {r.atrito_medio_antes} → {r.atrito_medio_depois} · "
              f"barreiras críticas: {r.criticos_antes} → {r.criticos_depois}")
        ref = (oraculo or {}).get("_referencia_prototipo")
        if ref:
            print(f"Referência do protótipo (imagens anexadas): {ref['indice_antes']} → {ref['indice_depois']} · "
                  f"críticas {ref['criticos_antes']} → {ref['criticos_depois']}")
        for m in r.aceitos:
            print(f"  {m.id}: {m.de} → {m.para} [{m.origem}] {_corta(m.motivo, LARGURA - 40)}")
            if m.fala_apos:
                print(f"       \"{_corta(m.fala_apos, LARGURA - 10)}\"")
        for d in r.descartados:
            print(f"  DESCARTADO {d.movimento.id} → {d.movimento.para}: {d.erro}")
        if r.usou_otimizador:
            print(f"  Otimizador acionado: {r.motivo_otimizador}")

    if run.verificacao:
        _titulo("7. VERIFICAÇÃO POR PERSONA (critérios do professor; os agentes não os veem)")
        total = ok = 0
        for v in run.verificacao:
            print(f"\n▶ {v.agente_id}")
            for c in v.codigo:
                total, ok = total + 1, ok + c.ok
                print(f"  {'✓' if c.ok else '✗'} [código] {c.criterio}: {c.valor}")
            for c in v.pedagogico:
                total, ok = total + 1, ok + c.atendido
                print(f"  {'✓' if c.atendido else '✗'} {c.criterio}")
                print(f"      {('“' + _corta(c.evidencia, LARGURA - 12) + '”') if c.atendido else _corta(c.comentario, LARGURA - 8)}")
            if v.erro:
                print(f"  auditoria falhou: {_corta(v.erro, LARGURA - 20)}")
        print(f"\nCritérios atendidos: {ok}/{total}")

    _titulo("8. TELEMETRIA")
    print("Etapas: " + " · ".join(f"{k} {v / 1000:.1f}s" for k, v in run.etapas_ms.items()))
    total = max((c.fim_ms for c in run.chamadas), default=1) or 1
    print(f"\n{'papel':<22}{'modelo':<30}{'lat.':>7}{'in':>7}{'out':>6}{'raz.':>6}{'US$':>10}{'tent':>5}  linha do tempo")
    for c in sorted(run.chamadas, key=lambda c: c.inicio_ms):
        ini, fim = int(c.inicio_ms / total * 40), max(int(c.inicio_ms / total * 40) + 1, int(c.fim_ms / total * 40))
        marca = " cache" if c.cache else " fallback" if c.fallback else ""
        barra = " " * ini + "█" * (fim - ini)
        erro = f"  ERRO: {_corta(c.erro, 40)}" if c.erro else ""
        print(f"{c.papel:<22}{_corta(c.modelo, 29):<30}{c.latencia_ms / 1000:>6.1f}s{c.tokens_entrada:>7}{c.tokens_saida:>6}"
              f"{c.tokens_raciocinio:>6}{c.custo_usd:>10.5f}{c.tentativas:>5}  {barra}{marca}{erro}")
    for rodada in ("r1:", "r2:"):
        cs = [c for c in run.chamadas if c.papel.startswith(rodada) and not c.erro]
        if len(cs) > 1:
            parede = max(c.fim_ms for c in cs) - min(c.inicio_ms for c in cs)
            soma = sum(c.latencia_ms for c in cs)
            print(f"Paralelismo {rodada[:-1]}: {len(cs)} agentes em {parede / 1000:.1f}s (soma sequencial "
                  f"{soma / 1000:.1f}s, mais lento {max(c.latencia_ms for c in cs) / 1000:.1f}s)")
    custo = sum(c.custo_usd for c in run.chamadas)
    tokens = sum(c.tokens_entrada + c.tokens_saida for c in run.chamadas)
    print(f"Chamadas: {len(run.chamadas)} · tokens: {tokens} · custo: US$ {custo:.4f} · modelos: {run.modelos}")
    if run.erro:
        print(f"\nERRO: {run.erro}")
