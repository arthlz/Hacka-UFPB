"""Exportação em Markdown do Plano de Aula DUA e do Documento Base para Geração de Slides."""

import re

from app.privacy_gate.anonymizer import ensure_safe

from .schemas import AulaOrquestrada, Pos, TurmaOrquestrada

ROTULOS_RECURSO = {
    "quadro": "Quadro branco e pincéis",
    "livro_didatico": "Livro didático por aluno",
    "copias_impressas": "Cópias / folhas impressas",
    "projetor": "Projetor / datashow",
    "computador_professor": "Computador do professor",
    "internet": "Internet funcionando na sala",
    "material_concreto": "Material concreto / manipulável",
    "caixa_som": "Caixa de som",
    "tablets": "Tablets escolares",
    "celulares_alunos": "Celulares liberados para uso",
}


ROTULOS_CURTOS = {
    "quadro": "quadro",
    "livro_didatico": "livro didático",
    "copias_impressas": "cópias impressas",
    "projetor": "projetor",
    "computador_professor": "computador do professor",
    "internet": "internet",
    "material_concreto": "material concreto",
    "caixa_som": "caixa de som",
    "tablets": "tablets",
    "celulares_alunos": "celulares",
}


def _recursos(itens: list[str]) -> str:
    return ", ".join(ROTULOS_RECURSO.get(r, r) for r in itens)


def _etapa_label(etapa_id: str) -> str:
    numero = etapa_id.strip().lstrip("eE")
    return f"Etapa {numero}" if numero.isdigit() else etapa_id


def _pos_label(p: Pos) -> str:
    return f"coluna {p.col + 1}, fileira {p.fila + 1}"


def _texto_restricao(texto: str) -> str:
    for chave, rotulo in ROTULOS_CURTOS.items():
        texto = re.sub(rf"\b{chave}\b", rotulo, texto)
    return texto


def exportar_plano_markdown(turma: TurmaOrquestrada, aula: AulaOrquestrada) -> str:
    if not aula.juiz:
        raise ValueError("O plano ainda não foi concluído.")
    j = aula.juiz
    linhas = [
        f"# Plano de Aula em DUA — {aula.disciplina}: {aula.assunto}",
        "",
        f"- **Turma:** {turma.nome} ({turma.turma.serie})",
        f"- **Total de alunos:** {turma.turma.total_alunos} ({len(turma.alunos)} acompanhados com especificidades)",
        f"- **Cadeiras confirmadas na sala:** {turma.sala.total_cadeiras} ({turma.sala.grade.cols} × {turma.sala.grade.filas})",
        f"- **Duração:** {turma.turma.duracao_min} min",
        f"- **Recursos disponíveis:** {_recursos(turma.turma.recursos)}",
    ]
    if j.plano.habilidades_bncc:
        linhas.append(f"- **BNCC:** {', '.join(j.plano.habilidades_bncc)}")
        for h in aula.habilidades_detalhe:
            if h.codigo in j.plano.habilidades_bncc:
                linhas.append(f"  - {h.codigo} · {h.objeto}: {h.para_o_professor}")
    if aula.possui_conteudo_base:
        linhas.append(
            f"- **Conteúdo base utilizado:** {aula.titulo_conteudo_base or 'Capítulo/texto enviado pelo professor'}"
        )
    linhas += [
        "",
        "## Objetivo da aula",
        "",
        j.plano.objetivo,
        "",
        "## Sequência didática",
        "",
    ]
    for e in j.plano.etapas:
        linhas += [
            f"### {_etapa_label(e.etapa_id)} · {e.titulo} ({e.minutos} min)",
            f"*Recursos:* {_recursos(e.recursos)}",
            "",
            e.descricao,
            "",
        ]
    if j.ajustes_dua:
        linhas += ["## Ajustes em Desenho Universal (DUA)", ""]
        for a in j.ajustes_dua:
            linhas.append(
                f"- **{', '.join(a.etapa_ids)}:** {a.descricao} *(beneficia: {', '.join(a.beneficiados)})*"
            )
        linhas.append("")
    if j.micro_adaptacoes:
        linhas += ["## Micro-adaptações por aluno acompanhado", ""]
        for m in j.micro_adaptacoes:
            linhas += [f"### {m.agente_id}", "", f"*{m.justificativa}*", ""]
            for it in m.itens:
                lac = f" · lacunas {', '.join(it.lacunas)}" if it.lacunas else ""
                linhas.append(
                    f"- **[{_etapa_label(it.etapa_id)} · {it.minutos_professor} min prof.{lac}]** {it.acao}"
                )
            linhas.append("")
    if j.conflitos_resolvidos:
        linhas += ["## Conciliações entre pedidos dos agentes", ""]
        for c in j.conflitos_resolvidos:
            linhas.append(
                f"- **{' × '.join(c.agentes)} ({c.tema}):** {c.decisao} — *{c.motivo}*"
            )
        linhas.append("")
    if j.vetos:
        linhas += ["## Ideias vetadas pelas restrições físicas da sala", ""]
        for v in j.vetos:
            linhas += [
                f"- **[{v.origem}]** *{v.sugestao}* — vetada por: {_texto_restricao(v.restricao_violada)} ({v.motivo}).",
                f"  - **Alternativa viável:** {v.alternativa}",
            ]
        linhas.append("")
    if aula.remanejamento:
        r = aula.remanejamento
        linhas += [
            "## Organização espacial da sala",
            "",
            f"- **Índice médio de atrito:** {r.atrito_medio_antes} → **{r.atrito_medio_depois}**",
            f"- **Barreiras espaciais críticas:** {r.criticos_antes} → **{r.criticos_depois}**",
            "",
        ]
        for m in r.aceitos:
            origem = f"da {_pos_label(m.de)} " if m.de else ""
            linhas.append(
                f"- **{m.id}:** {origem}para a {_pos_label(m.para)} — {m.motivo}"
            )
        linhas.append("")
    texto = "\n".join(linhas)
    ensure_safe(texto)
    return texto


def exportar_slides_markdown(aula: AulaOrquestrada) -> str:
    """Documento estruturado pronto para alimentar um gerador de slides (Marp/Gamma/PPTX) ou uso em sala."""
    doc = aula.documento_slides
    if not doc:
        raise ValueError("O documento base de slides ainda não foi gerado.")
    linhas = [
        f"# Documento Base para Geração de Slides — {doc.titulo_deck}",
        "",
        f"- **Disciplina:** {doc.disciplina}",
        f"- **Assunto:** {doc.assunto}",
        f"- **Série:** {doc.serie}",
        f"- **Objetivo:** {doc.objetivo_apresentacao}",
        f"- **Fonte de conteúdo base:** {doc.fonte_conteudo_base}",
        "",
        "## Diretrizes visuais (Desenho Universal para a Aprendizagem)",
        "",
        *[f"- {d}" for d in doc.diretrizes_visuais_dua],
        "",
    ]
    for lam in doc.laminas:
        linhas += [
            "---",
            "",
            f"## Lâmina {lam.numero}: {lam.titulo}",
            "",
            f"- **Etapa vinculada:** {_etapa_label(lam.etapa_id)} · **Tempo estimado:** {lam.tempo_min} min",
            "",
            "### Conteúdo visível no slide",
            *[f"- {topico}" for topico in lam.topicos_slide],
            "",
            "### Elemento visual / esquema para renderização",
            lam.elemento_visual,
            "",
        ]
        if lam.exemplo_ou_exercicio.strip():
            linhas += [
                "### Exemplo ou atividade da lâmina",
                lam.exemplo_ou_exercicio,
                "",
            ]
        linhas += [
            "### Equivalente direto no quadro branco (caso sem projetor)",
            lam.modo_quadro_sem_projetor,
            "",
            "### Notas de condução do professor",
            lam.notas_fala_professor,
            "",
        ]
    texto = "\n".join(linhas)
    ensure_safe(texto)
    return texto
