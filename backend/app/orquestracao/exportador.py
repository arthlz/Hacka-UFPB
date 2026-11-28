"""Exportação em Markdown do Plano de Aula DUA e do Documento Base para Geração de Slides."""

import html
import io
import re

import pymupdf

from app.privacy_gate.anonymizer import ensure_safe

from .schemas import AulaOrquestrada, PlanoAula, Pos, TurmaOrquestrada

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


def _rotulos_etapas(plano: PlanoAula) -> dict[str, str]:
    """Rótulo pela posição no plano: o modelo pode devolver e0/e1, o professor lê Etapa 1, 2..."""
    return {e.etapa_id: f"Etapa {i}" for i, e in enumerate(plano.etapas, 1)}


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
        "## Objetivo da aula (o mesmo para toda a turma)",
        "",
        j.plano.objetivo,
        "",
    ]
    if j.plano.pre_avaliacao_compactacao:
        linhas += [
            "## Checagem inicial (pré-avaliação e compactação)",
            "",
            j.plano.pre_avaliacao_compactacao,
            "",
        ]

    b = j.plano.barreiras_previstas
    if any(
        [
            b.engajamento,
            b.representacao,
            b.acao_e_expressao,
            b.sensorial_e_comunicacional,
        ]
    ):
        linhas += ["## Barreiras previstas", ""]
        for rotulo, itens in (
            ("Engajamento", b.engajamento),
            ("Representação", b.representacao),
            ("Ação e expressão", b.acao_e_expressao),
            ("Sensorial e comunicacional", b.sensorial_e_comunicacional),
        ):
            if itens:
                linhas.append(f"- **{rotulo}:** " + "; ".join(itens))
        linhas.append("")

    c1 = j.plano.camada_1_dua
    linhas += ["## Camada 1 · Opções para a turma inteira (DUA 3.0)", ""]
    for rotulo, itens in (
        ("Engajamento (o porquê)", c1.engajamento_opcoes),
        ("Representação (o quê)", c1.representacao_opcoes),
        ("Ação e expressão (o como)", c1.acao_expressao_opcoes),
    ):
        linhas.append(f"- **{rotulo}:** " + "; ".join(itens))
    linhas.append("")

    linhas += [
        "## Camada 2 · Organização e apoio",
        "",
        f"- **Agrupamento flexível:** {j.plano.camada_2.agrupamento_flexivel}",
        f"- **Coensino / papel do apoio:** {j.plano.camada_2.modelo_coensino_ou_papel_apoio}",
        "",
    ]

    c3 = j.plano.camada_3
    if (
        c3.acomodacoes_ativas
        or c3.tecnologias_assistivas_e_caa
        or c3.modificacoes_formais_pei_se_aplicavel
    ):
        linhas += ["## Camada 3 · Ajustes por perfil funcional", ""]
        if c3.acomodacoes_ativas:
            linhas.append(
                "- **Acomodações ativas:** " + "; ".join(c3.acomodacoes_ativas)
            )
        if c3.tecnologias_assistivas_e_caa:
            linhas.append(
                "- **Tecnologias assistivas e CAA:** "
                + "; ".join(c3.tecnologias_assistivas_e_caa)
            )
        if c3.modificacoes_formais_pei_se_aplicavel:
            linhas.append(
                "- **Modificações formais (PEI):** "
                + c3.modificacoes_formais_pei_se_aplicavel
            )
        linhas.append("")

    rotulos = _rotulos_etapas(j.plano)
    linhas += ["## Roteiro em blocos de tempo", ""]
    for e in j.plano.etapas:
        linhas += [
            f"### {rotulos.get(e.etapa_id, _etapa_label(e.etapa_id))} · {e.titulo} ({e.minutos} min)",
            f"*Recursos:* {_recursos(e.recursos)}",
            "",
            e.descricao,
            "",
        ]

    av = j.plano.avaliacao_formativa
    linhas += ["## Avaliação formativa e rubrica", ""]
    linhas.append("- **Critérios de sucesso:** " + "; ".join(av.criterios_sucesso))
    linhas.append(
        "- **Formatos equivalentes de entrega:** "
        + "; ".join(av.formatos_equivalentes_entrega)
    )
    if av.acomodacoes_na_avaliacao:
        linhas.append(
            "- **Acomodações na avaliação:** " + "; ".join(av.acomodacoes_na_avaliacao)
        )
    linhas.append("")

    mon = j.plano.monitoramento
    linhas += ["## Monitoramento e devolutiva", ""]
    linhas += [f"- {ind}" for ind in mon.indicadores_reducao_barreiras]
    linhas += [
        "",
        f"*Registro no PEI e devolutiva à família:* {mon.registro_pei_e_familia}",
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
                    f"- **[{rotulos.get(it.etapa_id, _etapa_label(it.etapa_id))} · {it.minutos_professor} min prof.{lac}]** {it.acao}"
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
    rotulos = _rotulos_etapas(aula.juiz.plano) if aula.juiz else {}
    for lam in doc.laminas:
        linhas += [
            "---",
            "",
            f"## Lâmina {lam.numero}: {lam.titulo}",
            "",
            f"- **Etapa vinculada:** {rotulos.get(lam.etapa_id, _etapa_label(lam.etapa_id))} · **Tempo estimado:** {lam.tempo_min} min",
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


def _esc(texto: str) -> str:
    return html.escape(str(texto))


def _lista_html(itens: list[str]) -> str:
    if not itens:
        return "<p class='vazio'>—</p>"
    return "<ul>" + "".join(f"<li>{_esc(i)}</li>" for i in itens) + "</ul>"


def _secao(titulo: str, corpo: str) -> str:
    return f"<h2>{_esc(titulo)}</h2>{corpo}"


def exportar_plano_pdf(turma: TurmaOrquestrada, aula: AulaOrquestrada) -> bytes:
    """Plano inclusivo em PDF, na estrutura de "Planejamento de Aula Para Neurodivergentes"."""
    if not aula.juiz:
        raise ValueError("O plano ainda não foi concluído.")
    j = aula.juiz
    plano = j.plano

    bncc = ""
    if plano.habilidades_bncc:
        bncc = "<p class='meta'><strong>BNCC:</strong> " + ", ".join(
            _esc(c) for c in plano.habilidades_bncc
        )
        for h in aula.habilidades_detalhe:
            if h.codigo in plano.habilidades_bncc:
                bncc += (
                    f"<br><span class='apoio'>{_esc(h.codigo)} · {_esc(h.objeto)}: "
                    f"{_esc(h.para_o_professor)}</span>"
                )
        bncc += "</p>"

    partes: list[str] = [
        "<h1>Plano de Aula Inclusivo</h1>",
        (
            f"<p class='sub'>{_esc(aula.disciplina)} · {_esc(aula.assunto)} · "
            f"{_esc(turma.nome)} ({_esc(turma.turma.serie)})</p>"
        ),
        (
            "<p class='meta'>"
            f"<strong>Duração:</strong> {turma.turma.duracao_min} min · "
            f"<strong>Alunos:</strong> {turma.turma.total_alunos} "
            f"({len(turma.alunos)} com especificidade) · "
            f"<strong>Cadeiras confirmadas:</strong> {turma.sala.total_cadeiras} "
            f"({turma.sala.grade.cols} × {turma.sala.grade.filas})<br>"
            f"<strong>Recursos:</strong> {_esc(_recursos(turma.turma.recursos))}"
            "</p>"
        ),
        bncc,
    ]
    if aula.possui_conteudo_base:
        partes.append(
            "<p class='meta'><strong>Conteúdo base:</strong> "
            f"{_esc(aula.titulo_conteudo_base or 'capítulo/texto enviado pelo professor')}</p>"
        )

    partes.append(
        _secao(
            "Objetivo de aprendizagem (igual para toda a turma)",
            f"<p class='destaque'>{_esc(plano.objetivo)}</p>",
        )
    )
    if plano.pre_avaliacao_compactacao:
        partes.append(
            _secao(
                "Checagem inicial", f"<p>{_esc(plano.pre_avaliacao_compactacao)}</p>"
            )
        )

    b = plano.barreiras_previstas
    if any(
        [
            b.engajamento,
            b.representacao,
            b.acao_e_expressao,
            b.sensorial_e_comunicacional,
        ]
    ):
        corpo = "".join(
            f"<h3>{_esc(rotulo)}</h3>{_lista_html(itens)}"
            for rotulo, itens in (
                ("Engajamento", b.engajamento),
                ("Representação", b.representacao),
                ("Ação e expressão", b.acao_e_expressao),
                ("Sensorial e comunicacional", b.sensorial_e_comunicacional),
            )
            if itens
        )
        partes.append(_secao("Barreiras previstas", corpo))

    c1 = plano.camada_1_dua
    partes.append(
        _secao(
            "Camada 1 · Opções para a turma inteira (DUA 3.0)",
            f"<h3>Engajamento — o porquê</h3>{_lista_html(c1.engajamento_opcoes)}"
            f"<h3>Representação — o quê</h3>{_lista_html(c1.representacao_opcoes)}"
            f"<h3>Ação e expressão — o como</h3>{_lista_html(c1.acao_expressao_opcoes)}",
        )
    )

    partes.append(
        _secao(
            "Camada 2 · Organização e apoio",
            f"<p><strong>Agrupamento flexível:</strong> "
            f"{_esc(plano.camada_2.agrupamento_flexivel)}</p>"
            f"<p><strong>Coensino / papel do apoio:</strong> "
            f"{_esc(plano.camada_2.modelo_coensino_ou_papel_apoio)}</p>",
        )
    )

    c3 = plano.camada_3
    if (
        c3.acomodacoes_ativas
        or c3.tecnologias_assistivas_e_caa
        or c3.modificacoes_formais_pei_se_aplicavel
    ):
        corpo = ""
        if c3.acomodacoes_ativas:
            corpo += f"<h3>Acomodações ativas</h3>{_lista_html(c3.acomodacoes_ativas)}"
        if c3.tecnologias_assistivas_e_caa:
            corpo += (
                "<h3>Tecnologias assistivas e CAA</h3>"
                f"{_lista_html(c3.tecnologias_assistivas_e_caa)}"
            )
        if c3.modificacoes_formais_pei_se_aplicavel:
            corpo += (
                "<h3>Modificações formais (PEI)</h3>"
                f"<p>{_esc(c3.modificacoes_formais_pei_se_aplicavel)}</p>"
            )
        partes.append(_secao("Camada 3 · Ajustes por perfil funcional", corpo))

    rotulos = _rotulos_etapas(plano)
    roteiro = "".join(
        f"<div class='bloco'><h3>{_esc(rotulos.get(e.etapa_id, _etapa_label(e.etapa_id)))} · {_esc(e.titulo)} "
        f"({e.minutos} min)</h3>"
        f"<p class='apoio'>Recursos: {_esc(_recursos(e.recursos))}</p>"
        f"<p>{_esc(e.descricao)}</p></div>"
        for e in plano.etapas
    )
    partes.append(_secao("Roteiro em blocos de tempo", roteiro))

    av = plano.avaliacao_formativa
    corpo_av = (
        f"<h3>Critérios de sucesso</h3>{_lista_html(av.criterios_sucesso)}"
        f"<h3>Formatos equivalentes de entrega</h3>"
        f"{_lista_html(av.formatos_equivalentes_entrega)}"
    )
    if av.acomodacoes_na_avaliacao:
        corpo_av += f"<h3>Acomodações na avaliação</h3>{_lista_html(av.acomodacoes_na_avaliacao)}"
    partes.append(_secao("Avaliação formativa e rubrica", corpo_av))

    mon = plano.monitoramento
    partes.append(
        _secao(
            "Monitoramento e devolutiva",
            f"{_lista_html(mon.indicadores_reducao_barreiras)}"
            f"<p><strong>Registro no PEI e devolutiva à família:</strong> "
            f"{_esc(mon.registro_pei_e_familia)}</p>",
        )
    )

    if j.micro_adaptacoes:
        corpo_micro = "".join(
            f"<h3>{_esc(m.agente_id)}</h3><p class='apoio'>{_esc(m.justificativa)}</p>"
            + _lista_html(
                [
                    f"{rotulos.get(it.etapa_id, _etapa_label(it.etapa_id))} · {it.minutos_professor} min do professor — {it.acao}"
                    for it in m.itens
                ]
            )
            for m in j.micro_adaptacoes
        )
        partes.append(_secao("Micro-adaptações por aluno acompanhado", corpo_micro))

    if aula.remanejamento:
        r = aula.remanejamento
        corpo_sala = (
            f"<p><strong>Índice médio de atrito:</strong> {r.atrito_medio_antes} → "
            f"<strong>{r.atrito_medio_depois}</strong> · "
            f"<strong>Barreiras críticas:</strong> {r.criticos_antes} → {r.criticos_depois}</p>"
        )
        corpo_sala += _lista_html(
            [
                f"{m.id}: da coluna {m.de.col + 1}, fileira {m.de.fila + 1} "
                f"para a coluna {m.para.col + 1}, fileira {m.para.fila + 1} — {m.motivo}"
                if m.de
                else f"{m.id}: para a coluna {m.para.col + 1}, fileira {m.para.fila + 1} — {m.motivo}"
                for m in r.aceitos
            ]
        )
        partes.append(_secao("Organização espacial da sala", corpo_sala))

    if j.vetos:
        partes.append(
            _secao(
                "Ideias vetadas pelas restrições da sala",
                _lista_html(
                    [
                        f"{v.origem}: {v.sugestao} — vetada por {_texto_restricao(v.restricao_violada)} "
                        f"({v.motivo}). Alternativa: {v.alternativa}"
                        for v in j.vetos
                    ]
                ),
            )
        )

    partes.append(
        "<p class='rodape'>Documento gerado pelo Simulador Agêntico de Sala de Aula "
        f"(DeepSeek) em {_esc(aula.finalizado_em or aula.criado_em)}. "
        "Os alunos aparecem como ALUNO_NN; o professor reidentifica pelo seu próprio cadastro.</p>"
    )

    corpo_html = "".join(partes)
    ensure_safe(re.sub(r"<[^>]+>", " ", corpo_html))
    html_doc = (
        f"<html><head><meta charset='utf-8'></head><body>{corpo_html}</body></html>"
    )

    css = """
    body { font-family: sans-serif; font-size: 10.5pt; color: #262B33; line-height: 1.45; }
    h1 { font-size: 20pt; margin: 0 0 4pt 0; color: #1F5A49; }
    h2 { font-size: 13pt; margin: 16pt 0 6pt 0; color: #1F5A49;
         border-bottom: 1pt solid #A9C9BD; padding-bottom: 2pt; }
    h3 { font-size: 11pt; margin: 10pt 0 3pt 0; color: #262B33; }
    p { margin: 4pt 0; }
    .sub { font-size: 12pt; margin: 0 0 6pt 0; }
    .meta { font-size: 9.5pt; color: #4A515C; }
    .apoio { font-size: 9pt; color: #4A515C; }
    .destaque { background: #E6F0EC; border-left: 3pt solid #1F5A49; padding: 6pt; }
    .bloco { margin-bottom: 8pt; }
    .vazio { color: #69707B; }
    ul { margin: 3pt 0 6pt 14pt; padding: 0; }
    li { margin-bottom: 2pt; }
    .rodape { margin-top: 18pt; font-size: 8.5pt; color: #69707B; }
    """

    story = pymupdf.Story(html=html_doc, user_css=css)
    buffer = io.BytesIO()
    writer = pymupdf.DocumentWriter(buffer)
    mediabox = pymupdf.paper_rect("a4")
    area = mediabox + (42, 42, -42, -42)
    mais = True
    while mais:
        device = writer.begin_page(mediabox)
        mais, _ = story.place(area)
        story.draw(device)
        writer.end_page()
    writer.close()
    return buffer.getvalue()
