"""Protocolo de comunicação entre agentes e Orquestrador, sem rede.

O transporte falso substitui só `LLM._completar`: validação, retentativa com feedback, fallback,
paralelismo, mural da réplica, Juiz e remanejamento rodam de verdade.
"""

import asyncio
import json
import re

import httpx2
import pytest
from openai import APITimeoutError

from motor.config import CASOS, Config
from motor.llm import LLM, Bruto, OrcamentoEsgotado, VazamentoDados
from motor.pipeline import Opcoes, Orquestrador
from motor.privacy import partes_protegidas, vazamentos
from motor.schemas import ORQUESTRADOR, TURMA, EntradaProfessor, Rascunho
from motor.verificacao import verificar

CASO = CASOS / "equacoes_7ano"
ENTRADA = EntradaProfessor.model_validate_json((CASO / "entrada.json").read_text(encoding="utf-8"))
ALUNOS = ["ALUNO_01", "ALUNO_02", "ALUNO_03"]
PESOS = {"ALUNO_01": (0.6, 1.0), "ALUNO_02": (0.3, 1.0), "ALUNO_03": (1.0, 0.4)}

PERFIL_TURMA = {"serie": "7º ano", "total_alunos": 38, "duracao_min": 50, "habilidades_bncc": ["EF07MA18"],
                "nivel_medio": "intermediário", "ritmo": "medio", "recursos": ["quadro", "livro_didatico"],
                "mediador": False, "nivel_ruido_base": "baixo", "observacoes": [], "suposicoes": []}

RASCUNHO = {
    "objetivo": "Resolver equações do 1º grau com operações inversas.",
    "habilidades_bncc": ["EF07MA18"],
    "etapas": [
        {"etapa_id": "e1", "titulo": "Abertura", "minutos": 10, "descricao": "O professor desenha uma balança.",
         "material": "Imagine um número misterioso que, ao ganhar o dobro de si, vira 18.", "recursos": ["quadro"]},
        {"etapa_id": "e2", "titulo": "Exemplos", "minutos": 15, "descricao": "Resolução no quadro.",
         "material": "Resolva 2x + 5 = 11. Passe o 5 para o outro lado.", "recursos": ["quadro"]},
        {"etapa_id": "e3", "titulo": "Lista", "minutos": 20, "descricao": "Os alunos copiam e resolvem a lista em grupos.",
         "material": "1) 3x - 4 = 11  2) 4x = 28  3) Justifique com suas palavras.", "recursos": ["quadro", "livro_didatico"]},
        {"etapa_id": "e4", "titulo": "Correção", "minutos": 5, "descricao": "Alunos leem as respostas em voz alta.",
         "material": "Quem quer ler a resposta da 2?", "recursos": ["quadro"]},
    ],
}


def texto_usuario(mensagens) -> str:
    conteudo = mensagens[1]["content"]
    return conteudo if isinstance(conteudo, str) else conteudo[0]["text"]


def bloco(texto: str, tag: str):
    m = re.search(rf"<{tag}>\n(.*?)\n</{tag}>", texto, re.DOTALL)
    return json.loads(m.group(1)) if m else None


def parecer_aluno(agente_id: str, trecho: str = "Passe o 5 para o outro lado") -> dict:
    return {
        "lacuna_mobilizada": "inversão de sinais", "barreiras_espaciais": ["longe do quadro"],
        "pontos_de_atrito": [{"etapa_id": "e2", "trecho_exato": trecho, "motivo": "troca o sinal", "severidade": "alto"}],
        "alertas": [{"icone": "visao", "texto": "Longe do quadro"}], "fala_espacial": "Daqui eu não vejo o quadro.",
        "pontos_positivos": [{"etapa_id": "e1", "motivo": "a balança ajuda"}], "pedido": f"pedido de {agente_id}",
    }


def juiz(mensagens) -> dict:
    texto = texto_usuario(mensagens)
    avaliados = [p["agente_id"] for p in bloco(texto, "pareceres") if p["tipo"] == "aluno"]
    lacunas = {p["agente_id"]: p["lacunas"] for p in bloco(texto, "perfis")}
    replicas = bloco(texto, "replicas") or []
    conflitos = sorted({tuple(sorted((r["agente_id"], x["para"]))) for r in replicas for x in r["reacoes"]
                        if x["posicao"] == "conflita"})
    movimentos = {"ALUNO_03": (2, 0), "ANCORA": (3, 0), "ALUNO_01": (4, 0), "ALUNO_02": (3, 2)}
    return {
        "plano": {"objetivo": "o", "habilidades_bncc": ["EF07MA18"], "etapas": [
            {"etapa_id": "p1", "titulo": "Agenda e balança", "minutos": 10, "descricao": "Agenda visível no quadro.", "recursos": ["quadro"]},
            {"etapa_id": "p2", "titulo": "Passos", "minutos": 15, "descricao": "Passos numerados com cores.", "recursos": ["quadro"]},
            {"etapa_id": "p3", "titulo": "Prática", "minutos": 20, "descricao": "Lista do livro em blocos de 3.", "recursos": ["livro_didatico"]},
            {"etapa_id": "p4", "titulo": "Fechamento", "minutos": 5, "descricao": "Respostas no quadro.", "recursos": ["quadro"]},
        ]},
        "ajustes_dua": [{"descricao": "Agenda visível no quadro.", "etapa_ids": ["p1"], "beneficiados": [*avaliados, TURMA]}],
        "micro_adaptacoes": [{"agente_id": a, "itens": [{"etapa_id": "p3", "acao": f"apoio para {a}", "minutos_professor": 2,
                                                         "lacunas": [x["id"] for x in lacunas.get(a, [])]}],
                              "justificativa": "j"} for a in avaliados],
        "conflitos_resolvidos": [{"agentes": list(c), "tema": "grupos", "decisao": "duplas fixas", "motivo": "m"} for c in conflitos],
        "vetos": [{"origem": "RASCUNHO", "sugestao": "copiar a lista", "restricao_violada": "sem cópias impressas",
                   "motivo": "m", "alternativa": "lista do livro didático"}],
        "remanejamento": [{"id": i, "para": {"col": c, "fila": f}, "motivo": "menos atrito"}
                          for i, (c, f) in movimentos.items() if i in avaliados or i == "ANCORA"],
        "metas_atividade": ["resolver ax + b = c"],
    }


def resposta_padrao(papel: str, mensagens) -> dict:
    texto = texto_usuario(mensagens)
    agente = papel.split(":")[-1]
    if papel.startswith("estruturador:") and agente != TURMA:
        visao, ruido = PESOS[agente]
        lacunas = [{"habilidade": "inversão de sinais", "evidencia": "2x + 5 = 11 → 2x = 11 + 5", "severidade": "alto"}]
        return {"necessidades": ["x"], "forcas": ["cálculo"], "lacunas": lacunas if agente == "ALUNO_01" else [],
                "cuidados": {},
                "requisitos_espaciais": {}, "pesos_espaciais": {"visao": visao, "sens_ruido": ruido},
                "diretrizes_comunicacao": ["frases curtas"]}
    if papel == "estruturador:TURMA":
        return dict(PERFIL_TURMA)
    if papel == "visao":
        return json.loads((CASO / "sala_referencia.json").read_text(encoding="utf-8"))
    if papel == "planejador":
        return RASCUNHO
    if papel == "r1:TURMA":
        return {"pontos_de_atrito": [{"etapa_id": "e3", "trecho_exato": "copiam e resolvem a lista", "motivo": "cópia lenta",
                                      "severidade": "medio"}], "riscos_de_ritmo": ["cópia"], "minutos_estimados": 58,
                "cobertura_bncc": [{"habilidade": "EF07MA18", "coberta": True, "etapa_ids": ["e2", "e3"]}],
                "pontos_positivos": [], "pedido": "menos cópia"}
    if papel.startswith("r1:"):
        return parecer_aluno(agente)
    if papel.startswith("r2:"):
        reacoes = [{"para": outro, "posicao": "conflita" if {agente, outro} == {"ALUNO_01", "ALUNO_02"} else "apoia",
                    "motivo": f"{agente} sobre {outro}", "proposta": "duplas fixas avisadas"} for outro in bloco(texto, "mural")]
        return {"reacoes": reacoes, "pedido_revisado": f"revisado de {agente}"}
    if papel == "juiz":
        return juiz(mensagens)
    if papel.startswith("auditor:"):
        n = len(re.search(r"<criterios>\n(.*?)\n</criterios>", texto, re.DOTALL).group(1).splitlines())
        return {"criterios": [{"indice": i, "atendido": i == 0, "evidencia": "Agenda visível no quadro." if i == 0 else "",
                               "comentario": "c"} for i in range(n)]}
    raise AssertionError(f"papel sem resposta: {papel}")


class LLMFalso(LLM):
    def __init__(self, cfg, roteiro=None):
        super().__init__(cfg)
        self.roteiro = roteiro or {}
        self.enviadas: list[tuple[str, str, list]] = []

    async def _completar(self, papel, cliente, modelo, mensagens, *args) -> Bruto:
        self.enviadas.append((papel, modelo, [dict(m) for m in mensagens]))
        await asyncio.sleep(0.02)
        fila = self.roteiro.get(papel)
        resposta = fila.pop(0) if fila else resposta_padrao(papel, mensagens)
        if isinstance(resposta, Exception):
            raise resposta
        if callable(resposta):
            resposta = resposta(mensagens)
        return Bruto(texto=json.dumps(resposta, ensure_ascii=False), modelo=modelo, tokens_entrada=100, tokens_saida=50,
                     custo_usd=0.0001)


def config(tmp_path, **extra) -> Config:
    return Config(_env_file=None, llm_api_key="teste", out_dir=tmp_path, fallback_model="reserva/modelo",
                  llm_backoff_s=0, **extra)


def rodar(tmp_path, roteiro=None, **opcoes):
    llm = LLMFalso(config(tmp_path), roteiro)
    run = asyncio.run(Orquestrador(llm.cfg, llm).executar(ENTRADA, CASO, Opcoes(**opcoes)))
    return run, llm


def test_protocolo_completo_de_comunicacao(tmp_path):
    run, llm = rodar(tmp_path)
    agentes = {*ALUNOS, TURMA}
    assert run.erro is None and run.juiz and not run.degradado
    assert {p.agente_id for p in run.pareceres} == agentes

    # Réplica: cada agente reagiu exatamente uma vez ao pedido de cada um dos outros.
    assert {r.agente_id for r in run.replicas} == agentes
    for r in run.replicas:
        assert sorted(x.para for x in r.reacoes) == sorted(agentes - {r.agente_id})

    trilha = {(m.de, m.para, m.tipo) for m in run.mensagens}
    for a in agentes:
        assert {(ORQUESTRADOR, a, "briefing"), (a, ORQUESTRADOR, "parecer"), (a, ORQUESTRADOR, "replica")} <= trilha
    assert {(ORQUESTRADOR, "TODOS", "mural"), ("ALUNO_02", "ALUNO_01", "reacao"), ("TURMA", "ALUNO_03", "reacao"),
            (ORQUESTRADOR, "JUIZ", "dossie"), ("JUIZ", "TODOS", "sintese"), ("JUIZ", "RASCUNHO", "veto")} <= trilha

    # O Juiz recebeu o dossiê completo e o conflito apontado na réplica virou regra rígida.
    _, modelo, mensagens = next(e for e in llm.enviadas if e[0] == "juiz")
    assert modelo == llm.cfg.judge_model
    assert len(bloco(texto_usuario(mensagens), "pareceres")) == 4 and len(bloco(texto_usuario(mensagens), "replicas")) == 4
    assert "ALUNO_01 × ALUNO_02" in mensagens[0]["content"]
    assert [c.agentes for c in run.juiz.conflitos_resolvidos] == [["ALUNO_01", "ALUNO_02"]]

    # Paralelismo real: as 4 chamadas da rodada 1 se sobrepõem no tempo.
    r1 = [c for c in run.chamadas if c.papel.startswith("r1:")]
    assert len(r1) == 4 and max(c.inicio_ms for c in r1) < min(c.fim_ms for c in r1)

    # A imagem da sala foi para o modelo de visão; nome real nenhum saiu da máquina.
    _, _, visao = next(e for e in llm.enviadas if e[0] == "visao")
    assert visao[1]["content"][1]["type"] == "image_url"
    protegidos = partes_protegidas({a.nome: "" for a in ENTRADA.alunos})
    for _, _, msgs in llm.enviadas:
        assert vazamentos(mensagens_em_texto(msgs), protegidos) == []

    rem = run.remanejamento
    assert rem.criticos_antes >= 1 and rem.criticos_depois == 0
    assert rem.atrito_medio_depois < rem.atrito_medio_antes and not rem.usou_otimizador
    assert any("A4" in aviso for aviso in run.avisos)


def mensagens_em_texto(mensagens) -> str:
    return "\n".join(m["content"] if isinstance(m["content"], str) else m["content"][0]["text"] for m in mensagens)


def test_retentativa_reenvia_o_erro_de_validacao(tmp_path):
    ruim = parecer_aluno("ALUNO_01", trecho="uma frase que não está no rascunho")
    run, llm = rodar(tmp_path, {"r1:ALUNO_01": [ruim]}, sem_imagem=True)
    assert next(c for c in run.chamadas if c.papel == "r1:ALUNO_01").tentativas == 2
    envios = [m for p, _, m in llm.enviadas if p == "r1:ALUNO_01"]
    assert len(envios) == 2 and "não aparece literalmente na etapa e2" in envios[1][-1]["content"]
    assert envios[1][-2]["role"] == "assistant"


def test_falha_de_um_agente_nao_derruba_o_lote(tmp_path):
    run, llm = rodar(tmp_path, sem_imagem=True, forcar_falha={"r1:ALUNO_02"})
    assert run.nao_avaliados == ["ALUNO_02"] and run.juiz and run.erro is None
    assert "ALUNO_02" not in {m.agente_id for m in run.juiz.micro_adaptacoes}
    assert "ALUNO_02" not in {r.agente_id for r in run.replicas}
    assert all("ALUNO_02" not in {x.para for x in r.reacoes} for r in run.replicas)
    sistema_juiz = next(m for p, _, m in llm.enviadas if p == "juiz")[0]["content"]
    assert "Agentes não avaliados (ALUNO_02)" in sistema_juiz
    # A falha é anunciada na hora, antes dos pareceres dos agentes que seguem trabalhando.
    tipos = [(m.de, m.tipo) for m in run.mensagens if m.rodada == 1 and m.tipo in ("falha", "parecer")]
    assert tipos[0] == ("ALUNO_02", "falha") and len(tipos) == 4


def test_juiz_refaz_quando_viola_restricao_ou_esquece_aluno(tmp_path):
    def juiz_ruim(mensagens):
        saida = juiz(mensagens)
        saida["micro_adaptacoes"] = [m for m in saida["micro_adaptacoes"] if m["agente_id"] != "ALUNO_03"]
        saida["micro_adaptacoes"][0]["itens"][0]["lacunas"] = []
        saida["plano"]["etapas"][1]["descricao"] = "Projete os exemplos no datashow."
        return saida

    run, llm = rodar(tmp_path, {"juiz": [juiz_ruim]}, sem_imagem=True)
    assert run.juiz and next(c for c in run.chamadas if c.papel == "juiz").tentativas == 2
    retorno = [m for p, _, m in llm.enviadas if p == "juiz"][1][-1]["content"]
    assert "faltam micro_adaptacoes para ['ALUNO_03']" in retorno and "'projetor'" in retorno
    assert "não tratam as lacunas ['L1']" in retorno
    assert run.juiz.micro_adaptacoes[0].itens[0].lacunas == ["L1"]


def test_agente_turma_fora_marca_execucao_degradada(tmp_path):
    run, _ = rodar(tmp_path, sem_imagem=True, forcar_falha={"r1:TURMA"})
    assert run.degradado and run.juiz and TURMA in run.nao_avaliados


def test_n_variavel_e_rodada_unica(tmp_path):
    run, llm = rodar(tmp_path, sem_imagem=True, alunos={"ALUNO_03"}, rodadas=1)
    assert [a.agente_id for a in run.alunos] == ["ALUNO_03"]
    assert "Marcador(es) A1, A2, A4 na sala sem agente nesta execução: ignorado(s)." in run.avisos
    assert {p.agente_id for p in run.pareceres} == {"ALUNO_03", TURMA}
    assert run.replicas == [] and not any(p.startswith("r2:") for p, _, _ in llm.enviadas)
    assert [m.agente_id for m in run.juiz.micro_adaptacoes] == ["ALUNO_03"]


def test_vazamento_no_estruturador_aborta_a_execucao(tmp_path):
    llm = LLMFalso(config(tmp_path))
    orquestrador = Orquestrador(llm.cfg, llm)
    entrada = ENTRADA.model_copy(deep=True)
    entrada.alunos[0].descricao += " Mora com a mãe, Joana Prates."
    original = llm.gerar

    async def espiao(schema, **kw):
        llm.protegidos.append("Joana Prates")  # simula um nome que a pseudonimização não conhecia
        return await original(schema, **kw)

    llm.gerar = espiao
    with pytest.raises(VazamentoDados):
        asyncio.run(orquestrador.executar(entrada, CASO, Opcoes(sem_imagem=True)))
    assert not any("Joana" in mensagens_em_texto(m) for _, _, m in llm.enviadas)


def test_guarda_de_privacidade_bloqueia_o_envio(tmp_path):
    llm = LLMFalso(config(tmp_path))
    llm.protegidos = ["Lucas"]
    with pytest.raises(VazamentoDados):
        asyncio.run(llm.gerar(Rascunho, papel="planejador", sistema="s", usuario="O lucas sentou na janela."))
    assert llm.enviadas == []


def test_fallback_quando_a_api_cai(tmp_path):
    queda = APITimeoutError(request=httpx2.Request("POST", "https://exemplo"))
    llm = LLMFalso(config(tmp_path), {"planejador": [queda, queda]})
    rascunho = asyncio.run(llm.gerar(Rascunho, papel="planejador", sistema="s", usuario="u"))
    assert rascunho.etapas[0].etapa_id == "e1"
    assert [m for _, m, _ in llm.enviadas] == [llm.cfg.fast_model, llm.cfg.fast_model, "reserva/modelo"]
    assert llm.chamadas[-1].fallback and llm.chamadas[-1].modelo == "reserva/modelo"


def test_teto_de_gasto(tmp_path):
    llm = LLMFalso(config(tmp_path, llm_budget_usd=0))
    with pytest.raises(OrcamentoEsgotado):
        asyncio.run(llm.gerar(Rascunho, papel="planejador", sistema="s", usuario="u"))


def test_estruturador_so_aceita_bncc_do_catalogo(tmp_path):
    chute = PERFIL_TURMA | {"habilidades_bncc": ["EF07MA18", "EF07MA99"]}
    run, llm = rodar(tmp_path, {"estruturador:TURMA": [chute]}, sem_imagem=True)
    assert run.turma.habilidades_bncc == ["EF07MA18"]
    envios = [m for p, _, m in llm.enviadas if p == "estruturador:TURMA"]
    assert "equações polinomiais de 1º grau" in envios[0][1]["content"]  # o catálogo vai no pedido
    assert "códigos fora de <catalogo_bncc>: ['EF07MA99']" in envios[1][-1]["content"]


def test_regras_da_turma_conferidas_por_codigo(tmp_path):
    run, llm = rodar(tmp_path, sem_imagem=True)
    [v] = asyncio.run(verificar(llm, run, {"TURMA": {"regras": True}}))
    assert [(c.ok, c.valor) for c in v.codigo] == [(True, "50 min"), (True, "ok"), (True, "ok")]
    run.juiz.plano.etapas[0].descricao = "Projete a agenda no datashow e faça atendimento individual de 6 min."
    [v] = asyncio.run(verificar(llm, run, {"TURMA": {"regras": True}}))
    assert [c.ok for c in v.codigo] == [True, False, False]
    assert not any(p.startswith("auditor:") for p, _, _ in llm.enviadas)


def test_verificacao_por_persona_exige_evidencia_literal(tmp_path):
    run, llm = rodar(tmp_path, sem_imagem=True)
    inventada = {"criterios": [{"indice": 0, "atendido": True, "evidencia": "trecho que o Juiz nunca escreveu",
                                "comentario": "c"}]}
    llm.roteiro["auditor:ALUNO_03"] = [inventada]
    oraculo = {"_sobre": "ignorado", "ALUNO_03": {
        "espacial": {"exposicao_ruido_max": 0.1, "dist_quadro_max": 0.0, "fila_max": 0, "ancora_adjacente": True},
        "pedagogico": ["Agenda no início"]}}
    [v] = asyncio.run(verificar(llm, run, oraculo))
    # (2,0) recebe 0,15 de ruído da janela: o limite de 0,1 tem que reprovar, cada regra com o seu limite.
    assert [c.ok for c in v.codigo] == [False, True, True, True]
    assert v.pedagogico[0].atendido and v.pedagogico[0].evidencia == "Agenda visível no quadro."
    assert next(c for c in llm.chamadas if c.papel == "auditor:ALUNO_03").tentativas == 2
