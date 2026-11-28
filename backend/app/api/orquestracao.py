"""Rotas HTTP e SSE do motor agêntico (DeepSeek em todos os contextos)."""

import asyncio
import json
from typing import Annotated

from fastapi import APIRouter, File, Form, Header, Query, Request, UploadFile
from fastapi.responses import Response, StreamingResponse
from starlette.concurrency import run_in_threadpool

from app.api.storage import require
from app.common import ApiProblem, new_id, now
from app.db.seed import lesson_page
from app.orquestracao import bncc as bncc_mod
from app.orquestracao import classroom as sala_mod
from app.orquestracao.classroom import reconciliar_cadeiras_grade
from app.orquestracao.etapas import (
    analisar_imagens_sala,
    disciplinas_com_catalogo,
    estruturar_aluno,
    estruturar_turma,
    perfil_aluno_minimo,
    perfil_turma_minimo,
)
from app.orquestracao.exportador import (
    exportar_plano_markdown,
    exportar_plano_pdf,
    exportar_slides_markdown,
)
from app.orquestracao.llm import FalhaLLM, ImagemMemoria
from app.orquestracao.schemas import (
    ANCORA,
    AtualizarSalaInput,
    AulaOrquestrada,
    ConteudoBaseExtraido,
    NovaAulaInput,
    PaginaConteudoBase,
    Restricoes,
    RevisaoInput,
    SalaConfirmada,
    SugestoesBNCC,
    TurmaFormularioInput,
    TurmaOrquestrada,
)
from app.privacy_gate.alias_registry import SessionAliasRegistry, letters
from app.privacy_gate.anonymizer import ensure_safe, scrub
from app.schemas.lesson import LessonDocument
from app.privacy_gate.pdf_extractor import extract
from app.privacy_gate.service import file_bytes, save_audit

router = APIRouter(prefix="/api/orquestracao", tags=["orquestracao"])

MAX_IMG_BYTES = 10 * 1024 * 1024
MAX_TXT_BYTES = 350 * 1024


def _detectar_mime_imagem(dados: bytes) -> str | None:
    if dados.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if dados.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if len(dados) >= 12 and dados[:4] == b"RIFF" and dados[8:12] == b"WEBP":
        return "image/webp"
    return None


def _limpar_texto_aula(texto: str) -> tuple[str, int]:
    if not texto.strip():
        return "", 0
    reg = SessionAliasRegistry(scope="lesson")
    aud = scrub(texto, reg)
    return aud.sanitized_text, len(aud.entities_removed)


def _limpar_texto_aluno(texto: str, indice: int, agente_id: str):
    reg = SessionAliasRegistry(start=indice, scope="student")
    aud = scrub(texto, reg)
    padrao_titular = f"[ALUNO_{letters(indice)}]"
    limpo = aud.sanitized_text.replace(padrao_titular, agente_id)
    ensure_safe(limpo)
    return limpo, aud


def _normalizar_sala_confirmada(
    sala: SalaConfirmada, posicoes_ocupadas: set[sala_mod.Pos]
) -> SalaConfirmada:
    ocupadas = set(posicoes_ocupadas)
    if sala.ancora:
        ocupadas.add(sala.ancora)
    grade, bloqueadas, cadeiras = reconciliar_cadeiras_grade(
        sala.total_cadeiras, sala.grade, sala.celulas_bloqueadas, ocupadas
    )
    return SalaConfirmada(
        total_cadeiras=cadeiras,
        grade=grade,
        estruturas=sala.estruturas,
        celulas_bloqueadas=bloqueadas,
        carteiras_moveis=sala.carteiras_moveis,
        ancora=sala.ancora,
        origem_layout=sala.origem_layout,
    )


@router.get("/status")
async def status_orquestracao(request: Request):
    cfg = request.app.state.settings
    return {
        "schema_version": "1.0",
        "deepseek_ativo": bool(cfg.llm_api_key),
        "provedor": "deepseek_openrouter",
        "modelo_rapido": cfg.fast_model,
        "modelo_visao": cfg.vision_model,
        "modelo_juiz": cfg.judge_model,
        "raciocinio_juiz": cfg.judge_reasoning_effort
        if cfg.judge_reasoning
        else "desligado",
        "modelo_fallback": cfg.fallback_model,
        "disciplinas_catalogo_bncc": disciplinas_com_catalogo(),
    }


@router.get("/bncc/sugestoes", response_model=SugestoesBNCC)
async def sugerir_habilidades_bncc(
    disciplina: Annotated[str, Query(min_length=2, max_length=120)],
    serie: Annotated[str, Query(max_length=120)] = "",
    assunto: Annotated[str, Query(max_length=240)] = "",
    titulo_conteudo_base: Annotated[str, Query(max_length=200)] = "",
):
    """Sugere habilidades da BNCC em linguagem de professor, sem exigir consulta ao documento."""
    disciplina_limpa, _ = _limpar_texto_aula(disciplina)
    assunto_limpo, _ = _limpar_texto_aula(assunto)
    titulo_limpo, _ = _limpar_texto_aula(titulo_conteudo_base)
    unidade, habilidades = bncc_mod.carregar(disciplina_limpa or disciplina)
    if not habilidades:
        return SugestoesBNCC(
            disciplina=disciplina_limpa,
            serie=serie,
            aviso=(
                "Ainda não há catálogo da BNCC para esta disciplina. "
                "O plano será gerado e as habilidades ficarão marcadas como dúvida para você conferir."
            ),
        )
    sugestoes = bncc_mod.sugerir(
        disciplina_limpa or disciplina,
        serie,
        assunto_limpo or assunto,
        titulo_limpo or titulo_conteudo_base,
    )
    aviso = ""
    if not sugestoes:
        aviso = (
            "Nenhuma habilidade casou com o assunto digitado. "
            "Escreva o assunto como aparece no livro ou confira as habilidades do ano."
        )
    return SugestoesBNCC(
        disciplina=disciplina_limpa,
        serie=serie,
        unidade_tematica=unidade,
        sugestoes=sugestoes,
        aviso=aviso,
    )


@router.post("/salas/analisar-imagens")
async def analisar_sala(
    request: Request,
    imagens: Annotated[list[UploadFile], File(...)],
    observacao_professor: Annotated[str, Form(max_length=2000)] = "",
    sala_sem_pessoas: Annotated[bool, Form()] = False,
):
    # A imagem segue para o provedor: vale a mesma conferência da leitura de fotos de /planejar.
    if not sala_sem_pessoas:
        raise ApiProblem(
            409,
            "PRIVACY_REVIEW_REQUIRED",
            "Confirme que as imagens mostram a sala vazia ou o mapa da sala, sem pessoas.",
        )
    if not imagens or len(imagens) > 4:
        raise ApiProblem(
            422, "VALIDATION_ERROR", "Envie de 1 a 4 imagens da sala de aula."
        )
    carregadas: list[ImagemMemoria] = []
    for arq in imagens:
        dados = await file_bytes(arq)
        if not dados:
            raise ApiProblem(
                422, "VALIDATION_ERROR", "Uma das imagens enviadas está vazia."
            )
        if len(dados) > MAX_IMG_BYTES:
            raise ApiProblem(
                413, "PAYLOAD_TOO_LARGE", "Cada imagem pode ter no máximo 10 MB."
            )
        mime = _detectar_mime_imagem(dados)
        if not mime:
            raise ApiProblem(
                415,
                "UNSUPPORTED_MEDIA_TYPE",
                "Formato inválido. Envie fotos ou mapas em PNG, JPG ou WEBP.",
            )
        carregadas.append(ImagemMemoria(mime_type=mime, dados=dados))

    obs_limpa, _ = _limpar_texto_aula(observacao_professor)
    llm = request.app.state.orquestracao_jobs.client_factory(request.app.state.settings)
    try:
        analise = await analisar_imagens_sala(llm, carregadas, obs_limpa)
    except FalhaLLM as e:
        raise ApiProblem(503, "LLM_UNAVAILABLE", str(e)) from None
    return {
        "schema_version": "1.0",
        "analise": analise.model_dump(mode="json"),
        "custo_usd": llm.custo_total_usd,
    }


@router.post("/conteudos-base/extrair")
async def extrair_conteudo_base(
    request: Request,
    arquivo: Annotated[UploadFile, File(...)],
):
    dados = await file_bytes(arquivo)
    nome = (arquivo.filename or "capitulo").lower()
    if nome.endswith(".pdf") or dados.startswith(b"%PDF-"):
        brutas = await run_in_threadpool(extract, dados)
        if any(not p.text for p in brutas):
            raise ApiProblem(
                422,
                "PRIVACY_GATE_FAILED",
                "Envie um PDF com texto selecionável nas páginas do capítulo.",
            )
        textos = [p.text.replace("\f", " ") for p in brutas]
        reg = SessionAliasRegistry(scope="lesson")
        aud = scrub("\f".join(textos), reg)
        partes = aud.sanitized_text.split("\f")
        paginas = [
            PaginaConteudoBase(indice=i, texto_limpo=t) for i, t in enumerate(partes, 1)
        ]
        primeira_linha = (
            paginas[0].texto_limpo.splitlines()[0].strip() if paginas else ""
        )
        titulo = primeira_linha[:120] or "Capítulo do livro didático"
        texto_unido = "\n\n".join(
            f"[Página {p.indice}]\n{p.texto_limpo}" for p in paginas
        )
        removidas = len(aud.entities_removed)
        async with request.app.state.db.connection() as conn:
            await save_audit(conn, aud, "lesson")
    elif nome.endswith((".txt", ".md")) or not dados.startswith(
        (b"\x89PNG", b"\xff\xd8")
    ):
        if len(dados) > MAX_TXT_BYTES:
            raise ApiProblem(
                413,
                "PAYLOAD_TOO_LARGE",
                "Texto base acima de 350 KB. Envie só o capítulo.",
            )
        try:
            bruto = dados.decode("utf-8")
        except UnicodeDecodeError:
            bruto = dados.decode("latin-1", errors="ignore")
        if not bruto.strip():
            raise ApiProblem(
                422, "VALIDATION_ERROR", "O arquivo de texto enviado está vazio."
            )
        texto_unido, removidas = _limpar_texto_aula(bruto)
        blocos = [b.strip() for b in texto_unido.split("\n\n") if b.strip()]
        paginas = [PaginaConteudoBase(indice=1, texto_limpo=texto_unido)]
        titulo = blocos[0].splitlines()[0][:120] if blocos else "Conteúdo base"
    else:
        raise ApiProblem(
            415,
            "UNSUPPORTED_MEDIA_TYPE",
            "Envie o capítulo base em PDF, TXT ou Markdown (ou cole o texto no campo).",
        )

    extraido = ConteudoBaseExtraido(
        titulo_sugerido=titulo,
        total_paginas=len(paginas),
        caracteres=len(texto_unido),
        texto_limpo=texto_unido[:60000],
        paginas=paginas,
        entidades_removidas=removidas,
    )
    ensure_safe(extraido.model_dump_json())
    return {"schema_version": "1.0", "conteudo": extraido.model_dump(mode="json")}


@router.post("/turmas", status_code=201)
async def criar_turma(request: Request, form: TurmaFormularioInput):
    nome_limpo, rem_nome = _limpar_texto_aula(form.nome)
    serie_limpa, rem_serie = _limpar_texto_aula(form.serie)
    desc_turma_limpa, rem_t = _limpar_texto_aula(form.descricao_turma)
    dinamica_limpa, rem_d = _limpar_texto_aula(form.dinamica_sala)
    estruturas_limpas = [
        e.model_copy(update={"descricao": _limpar_texto_aula(e.descricao)[0]})
        for e in form.sala.estruturas
    ]
    ocupadas = {a.posicao for a in form.alunos if a.posicao is not None}
    sala = _normalizar_sala_confirmada(
        form.sala.model_copy(update={"estruturas": estruturas_limpas}), ocupadas
    )

    entidades_removidas = rem_nome + rem_serie + rem_t + rem_d
    audits_alunos = []
    alunos_preparados = []
    for idx, item in enumerate(form.alunos):
        agente_id = f"ALUNO_{idx + 1:02d}"
        limpo, aud = _limpar_texto_aluno(item.descricao, idx, agente_id)
        entidades_removidas += len(aud.entities_removed)
        audits_alunos.append(aud)
        alunos_preparados.append((agente_id, limpo, item.posicao))

    form_limpo = form.model_copy(
        update={
            "nome": nome_limpo or "Turma",
            "serie": serie_limpa or form.serie,
            "descricao_turma": desc_turma_limpa,
            "dinamica_sala": dinamica_limpa,
            "sala": sala,
        }
    )

    llm = request.app.state.orquestracao_jobs.client_factory(request.app.state.settings)
    avisos: list[str] = []
    if sala.total_cadeiras < form.total_alunos:
        avisos.append(
            f"A sala tem {sala.total_cadeiras} cadeiras confirmadas para {form.total_alunos} alunos na turma."
        )

    res_turma, *res_alunos = await asyncio.gather(
        estruturar_turma(llm, form_limpo),
        *(
            estruturar_aluno(llm, aid, desc, pos)
            for aid, desc, pos in alunos_preparados
        ),
        return_exceptions=True,
    )
    if isinstance(res_turma, BaseException):
        perfil_turma = perfil_turma_minimo(form_limpo)
        avisos.append(
            "Síntese automática da turma indisponível; usando relato direto do professor."
        )
    else:
        perfil_turma = res_turma

    perfis_alunos = []
    for (aid, desc, pos), r in zip(alunos_preparados, res_alunos, strict=True):
        if isinstance(r, BaseException):
            avisos.append(
                f"Estruturação automática indisponível para {aid}; usando relato direto."
            )
            perfis_alunos.append(perfil_aluno_minimo(aid, desc, pos))
        else:
            perfis_alunos.append(r)

    campos = sala_mod.calcular_campos(sala, perfil_turma.nivel_ruido_base)
    mapa = sala_mod.exportar_mapa(sala, campos)
    layout = {p.agente_id: p.posicao for p in perfis_alunos if p.posicao} | (
        {ANCORA: sala.ancora} if sala.ancora else {}
    )
    vetores = sala_mod.vetores(perfis_alunos, layout, campos)
    media, criticos = sala_mod.resumo_atrito(vetores)

    agora = now()
    turma_obj = TurmaOrquestrada(
        id=new_id("trm"),
        nome=form_limpo.nome,
        criado_em=agora,
        atualizado_em=agora,
        turma=perfil_turma,
        sala=sala,
        mapa_espacial=mapa,
        alunos=perfis_alunos,
        vetores_atuais=vetores,
        atrito_medio_atual=media,
        criticos_atuais=criticos,
        entidades_removidas_total=entidades_removidas,
        avisos=avisos,
    )
    dump = turma_obj.model_dump_json()
    ensure_safe(dump)

    async with request.app.state.db.connection() as conn:
        await conn.execute("BEGIN IMMEDIATE")
        for aud in audits_alunos:
            await save_audit(conn, aud, "student")
        await conn.execute(
            "INSERT INTO turmas_orquestradas(id, body) VALUES(?, ?)",
            (turma_obj.id, dump),
        )
    return {
        "schema_version": "1.0",
        "turma": turma_obj.model_dump(mode="json"),
        "custo_estrutura_usd": llm.custo_total_usd,
    }


@router.get("/turmas")
async def listar_turmas(
    request: Request,
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    async with request.app.state.db.connection() as conn:
        rows = await conn.execute_fetchall(
            "SELECT body FROM turmas_orquestradas ORDER BY rowid DESC LIMIT ? OFFSET ?",
            (limit, offset),
        )
        count = await conn.execute_fetchall("SELECT count(*) FROM turmas_orquestradas")
    return {
        "schema_version": "1.0",
        "items": [json.loads(r[0]) for r in rows],
        "total": count[0][0],
        "limit": limit,
        "offset": offset,
    }


@router.get("/turmas/{turma_id}")
async def obter_turma(request: Request, turma_id: str):
    async with request.app.state.db.connection() as conn:
        raw = await require(conn, "turmas_orquestradas", turma_id)
    return {"schema_version": "1.0", "turma": raw}


@router.delete("/turmas/{turma_id}")
async def remover_turma(request: Request, turma_id: str):
    async with request.app.state.db.connection() as conn:
        await require(conn, "turmas_orquestradas", turma_id)
        aulas = await conn.execute_fetchall(
            "SELECT id FROM aulas_orquestradas WHERE turma_id=?", (turma_id,)
        )
    for (aula_id,) in aulas:
        await request.app.state.orquestracao_jobs.cancelar(aula_id)
    async with request.app.state.db.connection() as conn:
        await conn.execute(
            "DELETE FROM aula_eventos WHERE aula_id IN"
            " (SELECT id FROM aulas_orquestradas WHERE turma_id=?)",
            (turma_id,),
        )
        await conn.execute(
            "DELETE FROM aulas_orquestradas WHERE turma_id=?", (turma_id,)
        )
        await conn.execute(
            "DELETE FROM turmas_orquestradas WHERE id=?", (turma_id,)
        )
    return {"schema_version": "1.0", "deleted": True}


@router.put("/turmas/{turma_id}/sala")
async def atualizar_sala_turma(
    request: Request, turma_id: str, form: AtualizarSalaInput
):
    async with request.app.state.db.connection() as conn:
        raw = await require(conn, "turmas_orquestradas", turma_id)
        turma = TurmaOrquestrada.model_validate(raw)

        novos_alunos = []
        ocupadas_alunos: dict[sala_mod.Pos, str] = {}
        for aluno in turma.alunos:
            pos = form.posicoes_alunos.get(aluno.agente_id, aluno.posicao)
            if pos is not None:
                if not form.sala.grade.contem(pos):
                    raise ApiProblem(
                        422,
                        "VALIDATION_ERROR",
                        f"{aluno.agente_id}: posição fora da grade.",
                    )
                if form.sala.ancora and pos == form.sala.ancora:
                    raise ApiProblem(
                        422,
                        "VALIDATION_ERROR",
                        f"{aluno.agente_id} coincide com o colega-âncora.",
                    )
                if pos in ocupadas_alunos:
                    raise ApiProblem(
                        422, "VALIDATION_ERROR", f"Duas pessoas na carteira {pos}."
                    )
                ocupadas_alunos[pos] = aluno.agente_id
            novos_alunos.append(aluno.model_copy(update={"posicao": pos}))

        estruturas_limpas = [
            e.model_copy(update={"descricao": _limpar_texto_aula(e.descricao)[0]})
            for e in form.sala.estruturas
        ]
        sala = _normalizar_sala_confirmada(
            form.sala.model_copy(update={"estruturas": estruturas_limpas}),
            set(ocupadas_alunos.keys()),
        )
        bloqueadas = set(sala.celulas_bloqueadas)
        for p in ocupadas_alunos:
            if p in bloqueadas:
                raise ApiProblem(
                    422,
                    "VALIDATION_ERROR",
                    f"A carteira {p} está sem cadeira disponível.",
                )

        mudancas_turma = {}
        if form.recursos is not None:
            mudancas_turma["recursos"] = list(dict.fromkeys(form.recursos))
        if form.nivel_ruido_base is not None:
            mudancas_turma["nivel_ruido_base"] = form.nivel_ruido_base
        if form.total_alunos is not None:
            mudancas_turma["total_alunos"] = form.total_alunos
        if form.duracao_min is not None:
            mudancas_turma["duracao_min"] = form.duracao_min
        if form.mediador is not None:
            mudancas_turma["mediador"] = form.mediador

        novo_perfil_turma = turma.turma.model_copy(update=mudancas_turma)
        campos = sala_mod.calcular_campos(sala, novo_perfil_turma.nivel_ruido_base)
        mapa = sala_mod.exportar_mapa(sala, campos)
        layout = {p.agente_id: p.posicao for p in novos_alunos if p.posicao} | (
            {ANCORA: sala.ancora} if sala.ancora else {}
        )
        vetores = sala_mod.vetores(novos_alunos, layout, campos)
        media, criticos = sala_mod.resumo_atrito(vetores)
        atualizada = turma.model_copy(
            update={
                "atualizado_em": now(),
                "turma": novo_perfil_turma,
                "sala": sala,
                "mapa_espacial": mapa,
                "alunos": novos_alunos,
                "vetores_atuais": vetores,
                "atrito_medio_atual": media,
                "criticos_atuais": criticos,
            }
        )
        dump = atualizada.model_dump_json()
        ensure_safe(dump)
        await conn.execute(
            "UPDATE turmas_orquestradas SET body=? WHERE id=?",
            (dump, turma_id),
        )
    return {"schema_version": "1.0", "turma": atualizada.model_dump(mode="json")}


@router.post("/turmas/{turma_id}/aulas", status_code=202)
async def iniciar_aula(request: Request, turma_id: str, form: NovaAulaInput):
    cfg = request.app.state.settings
    async with request.app.state.db.connection() as conn:
        raw = await require(conn, "turmas_orquestradas", turma_id)
    turma = TurmaOrquestrada.model_validate(raw)

    disciplina_limpa, _ = _limpar_texto_aula(form.disciplina)
    assunto_limpo, _ = _limpar_texto_aula(form.assunto)
    titulo_base_limpo, _ = _limpar_texto_aula(form.titulo_conteudo_base)
    conteudo_base_limpo, _ = _limpar_texto_aula(form.conteudo_base)
    roteiro_limpo, _ = _limpar_texto_aula(form.roteiro_basico)

    escolhidas = list(
        dict.fromkeys(c.strip().upper() for c in form.habilidades_escolhidas)
    )
    invalidas = bncc_mod.desconhecidos(disciplina_limpa or form.disciplina, escolhidas)
    if invalidas:
        raise ApiProblem(
            422,
            "VALIDATION_ERROR",
            "Habilidade da BNCC não encontrada para esta disciplina: "
            + ", ".join(invalidas)
            + ". Use as sugestões do formulário.",
        )

    restricoes = Restricoes(
        total_alunos=turma.turma.total_alunos,
        alunos_sem_especificidade=max(0, turma.turma.total_alunos - len(turma.alunos)),
        duracao_min=turma.turma.duracao_min,
        recursos=turma.turma.recursos,
        mediador=turma.turma.mediador,
        nivel_ruido_base=turma.turma.nivel_ruido_base,
        teto_minutos_professor=cfg.teto_minutos_professor,
        total_cadeiras=turma.sala.total_cadeiras,
    )
    aula = AulaOrquestrada(
        id=new_id("aul"),
        turma_id=turma.id,
        status="CRIADA",
        progresso_pct=0,
        criado_em=now(),
        disciplina=disciplina_limpa or form.disciplina,
        assunto=assunto_limpo or form.assunto,
        titulo_conteudo_base=titulo_base_limpo,
        roteiro_basico=roteiro_limpo,
        habilidades_escolhidas=escolhidas,
        possui_conteudo_base=bool(conteudo_base_limpo.strip()),
        conteudo_base_resumo=conteudo_base_limpo[:420],
        conteudo_base_texto=conteudo_base_limpo,
        rodadas=form.rodadas,
        modelos={
            "rapido": cfg.fast_model,
            "visao": cfg.vision_model,
            "juiz": cfg.judge_model,
            "raciocinio_juiz": cfg.judge_reasoning_effort
            if cfg.judge_reasoning
            else "desligado",
            "fallback": cfg.fallback_model,
        },
        restricoes=restricoes,
        degradado=turma.turma.degradado,
    )
    dump = aula.model_dump_json()
    ensure_safe(dump)

    async with request.app.state.db.connection() as conn:
        await conn.execute(
            "INSERT INTO aulas_orquestradas(id, turma_id, status, body) VALUES(?, ?, ?, ?)",
            (aula.id, turma.id, aula.status, dump),
        )
    request.app.state.orquestracao_jobs.iniciar(aula.id, turma, conteudo_base_limpo)
    base_url = f"/api/orquestracao/aulas/{aula.id}"
    return {
        "schema_version": "1.0",
        "aula_id": aula.id,
        "status": aula.status,
        "events_url": f"{base_url}/eventos",
        "result_url": base_url,
    }


@router.get("/aulas")
async def listar_aulas(
    request: Request,
    turma_id: str | None = Query(None),
    limit: int = Query(30, ge=1, le=100),
    offset: int = Query(0, ge=0),
):
    where = " WHERE turma_id=?" if turma_id else ""
    args = (turma_id,) if turma_id else ()
    async with request.app.state.db.connection() as conn:
        rows = await conn.execute_fetchall(
            f"SELECT body FROM aulas_orquestradas{where} ORDER BY rowid DESC LIMIT ? OFFSET ?",
            (*args, limit, offset),
        )
        count = await conn.execute_fetchall(
            f"SELECT count(*) FROM aulas_orquestradas{where}",
            args,
        )
    return {
        "schema_version": "1.0",
        "items": [json.loads(r[0]) for r in rows],
        "total": count[0][0],
        "limit": limit,
        "offset": offset,
    }


@router.get("/aulas/{aula_id}")
async def obter_aula(request: Request, aula_id: str):
    async with request.app.state.db.connection() as conn:
        raw = await require(conn, "aulas_orquestradas", aula_id)
    return raw


@router.delete("/aulas/{aula_id}")
async def remover_aula(request: Request, aula_id: str):
    async with request.app.state.db.connection() as conn:
        await require(conn, "aulas_orquestradas", aula_id)
    await request.app.state.orquestracao_jobs.cancelar(aula_id)
    async with request.app.state.db.connection() as conn:
        await conn.execute("DELETE FROM aula_eventos WHERE aula_id=?", (aula_id,))
        await conn.execute("DELETE FROM aulas_orquestradas WHERE id=?", (aula_id,))
    return {"schema_version": "1.0", "deleted": True}


@router.get("/aulas/{aula_id}/eventos")
async def eventos_aula(
    request: Request,
    aula_id: str,
    last_event_id: str | None = Header(None),
):
    async with request.app.state.db.connection() as conn:
        await require(conn, "aulas_orquestradas", aula_id)
        cursor = 0
        if last_event_id:
            rows = await conn.execute_fetchall(
                "SELECT seq FROM aula_eventos WHERE aula_id=? AND id=?",
                (aula_id, last_event_id),
            )
            if rows:
                cursor = rows[0][0]
    return StreamingResponse(
        request.app.state.orquestracao_jobs.stream(aula_id, cursor),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/aulas/{aula_id}/plano.md")
async def baixar_plano_markdown(request: Request, aula_id: str):
    async with request.app.state.db.connection() as conn:
        raw_aula = await require(conn, "aulas_orquestradas", aula_id)
        aula = AulaOrquestrada.model_validate(raw_aula)
        raw_turma = await require(conn, "turmas_orquestradas", aula.turma_id)
        turma = TurmaOrquestrada.model_validate(raw_turma)
    if not aula.juiz:
        raise ApiProblem(
            409, "CONFLICT", "A orquestração ainda não gerou o plano final."
        )
    md = exportar_plano_markdown(turma, aula)
    return Response(
        md,
        media_type="text/markdown; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="plano-{aula.id}.md"'},
    )


@router.get("/aulas/{aula_id}/roteiro-slides.md")
async def baixar_slides_markdown(request: Request, aula_id: str):
    async with request.app.state.db.connection() as conn:
        raw_aula = await require(conn, "aulas_orquestradas", aula_id)
        aula = AulaOrquestrada.model_validate(raw_aula)
    if not aula.documento_slides:
        raise ApiProblem(
            409,
            "CONFLICT",
            "O documento base para geração de slides ainda não está disponível.",
        )
    md = exportar_slides_markdown(aula)
    return Response(
        md,
        media_type="text/markdown; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="documento-slides-{aula.id}.md"'
        },
    )


def _textos_do_material(aula: AulaOrquestrada) -> list[str]:
    """Conteúdo que os alunos leem: uma página por lâmina do documento de slides."""
    if aula.documento_slides:
        textos = []
        for lamina in aula.documento_slides.laminas:
            linhas = [lamina.titulo, *(f"- {topico}" for topico in lamina.topicos_slide)]
            if lamina.exemplo_ou_exercicio.strip():
                linhas += ["", lamina.exemplo_ou_exercicio.strip()]
            if lamina.modo_quadro_sem_projetor.strip():
                linhas += ["", f"Sem projetor: {lamina.modo_quadro_sem_projetor.strip()}"]
            textos.append("\n".join(linhas))
        return textos
    if aula.juiz:
        return [
            "\n".join(
                [etapa.titulo, etapa.descricao, "Recursos: " + ", ".join(etapa.recursos)]
            )
            for etapa in aula.juiz.plano.etapas
        ]
    return []


@router.post("/aulas/{aula_id}/material-avaliacao")
async def material_avaliacao(request: Request, aula_id: str):
    """Leva o plano gerado para a Avaliação da aula, sem exportar e subir PDF."""
    async with request.app.state.db.connection() as conn:
        raw = await require(conn, "aulas_orquestradas", aula_id)
        aula = AulaOrquestrada.model_validate(raw)
        if aula.status != "CONCLUIDA" or not aula.juiz:
            raise ApiProblem(
                409, "CONFLICT", "A orquestração ainda não gerou o plano final."
            )
        nome = f"plano-{aula.id}.md"
        existentes = await conn.execute_fetchall(
            "SELECT body FROM lessons"
            " WHERE json_extract(body,'$.filename')=? AND deleted_at IS NULL",
            (nome,),
        )
        if existentes:
            return {
                "schema_version": "1.0",
                "aula_id": aula.id,
                "lesson": LessonDocument.model_validate_json(existentes[0][0]),
            }
        textos = _textos_do_material(aula)
        if not textos:
            raise ApiProblem(409, "CONFLICT", "A aula não tem conteúdo para avaliar.")
        pages = [lesson_page(i, texto, "manual") for i, texto in enumerate(textos, 1)]
        lesson = LessonDocument(
            id=new_id("les"),
            filename=nome,
            total_pages=len(pages),
            pages=pages,
            anonymization_audit_id=None,
            created_at=now(),
        )
        dump = lesson.model_dump_json()
        ensure_safe(dump)
        await conn.execute(
            "INSERT INTO lessons(id,body) VALUES(?,?)", (lesson.id, dump)
        )
    return {"schema_version": "1.0", "aula_id": aula.id, "lesson": lesson}


@router.get("/aulas/{aula_id}/plano.pdf")
async def baixar_plano_pdf(request: Request, aula_id: str):
    async with request.app.state.db.connection() as conn:
        raw_aula = await require(conn, "aulas_orquestradas", aula_id)
        aula = AulaOrquestrada.model_validate(raw_aula)
        raw_turma = await require(conn, "turmas_orquestradas", aula.turma_id)
        turma = TurmaOrquestrada.model_validate(raw_turma)
    if not aula.juiz:
        raise ApiProblem(
            409, "CONFLICT", "A orquestração ainda não gerou o plano final."
        )
    pdf = await run_in_threadpool(exportar_plano_pdf, turma, aula)
    return Response(
        pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="plano-inclusivo-{aula.id}.pdf"'
        },
    )


@router.post("/aulas/{aula_id}/validar")
async def validar_plano(request: Request, aula_id: str):
    """Professor confirma o plano: fica registrado que aquela versão foi aceita."""
    async with request.app.state.db.connection() as conn:
        raw = await require(conn, "aulas_orquestradas", aula_id)
        aula = AulaOrquestrada.model_validate(raw)
        if aula.status != "CONCLUIDA" or not aula.juiz:
            raise ApiProblem(
                409, "CONFLICT", "Só é possível validar um plano já concluído."
            )
        aula.validada_em = now()
        dump = aula.model_dump_json()
        ensure_safe(dump)
        await conn.execute(
            "UPDATE aulas_orquestradas SET body=? WHERE id=?", (dump, aula_id)
        )
    return {"schema_version": "1.0", "aula": aula.model_dump(mode="json")}


@router.post("/aulas/{aula_id}/revisoes", status_code=202)
async def pedir_ajustes(request: Request, aula_id: str, form: RevisaoInput):
    """Professor pede ajustes: gera uma nova versão a partir do plano entregue."""
    cfg = request.app.state.settings
    async with request.app.state.db.connection() as conn:
        raw = await require(conn, "aulas_orquestradas", aula_id)
        base = AulaOrquestrada.model_validate(raw)
        raw_turma = await require(conn, "turmas_orquestradas", base.turma_id)
        turma = TurmaOrquestrada.model_validate(raw_turma)
    if base.status != "CONCLUIDA" or not base.juiz:
        raise ApiProblem(
            409, "CONFLICT", "Só é possível pedir ajustes de um plano já concluído."
        )

    ajustes_limpos, _ = _limpar_texto_aula(form.ajustes)
    if not ajustes_limpos.strip():
        raise ApiProblem(422, "VALIDATION_ERROR", "Descreva o que deve mudar no plano.")

    nova = base.model_copy(
        update={
            "id": new_id("aul"),
            "status": "CRIADA",
            "progresso_pct": 0,
            "criado_em": now(),
            "finalizado_em": None,
            "aula_base_id": base.id,
            "ajustes_professor": ajustes_limpos,
            "rodadas": form.rodadas,
            "validada_em": None,
            "rascunho": None,
            "pareceres": [],
            "mural": {},
            "replicas": [],
            "nao_avaliados": [],
            "juiz": None,
            "remanejamento": None,
            "documento_slides": None,
            "mensagens": [],
            "chamadas": [],
            "etapas_ms": {},
            "custo_total_usd": 0.0,
            "custo_total_brl": 0.0,
            "avisos": [],
            "erro": None,
            "modelos": {
                "rapido": cfg.fast_model,
                "visao": cfg.vision_model,
                "juiz": cfg.judge_model,
                "raciocinio_juiz": cfg.judge_reasoning_effort
                if cfg.judge_reasoning
                else "desligado",
                "fallback": cfg.fallback_model,
            },
        }
    )
    dump = nova.model_dump_json()
    ensure_safe(dump)
    async with request.app.state.db.connection() as conn:
        await conn.execute(
            "INSERT INTO aulas_orquestradas(id, turma_id, status, body) VALUES(?, ?, ?, ?)",
            (nova.id, turma.id, nova.status, dump),
        )
    request.app.state.orquestracao_jobs.iniciar(
        nova.id, turma, nova.conteudo_base_texto
    )
    base_url = f"/api/orquestracao/aulas/{nova.id}"
    return {
        "schema_version": "1.0",
        "aula_id": nova.id,
        "aula_base_id": base.id,
        "status": nova.status,
        "events_url": f"{base_url}/eventos",
        "result_url": base_url,
    }
