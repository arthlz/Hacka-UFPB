"""Testes ponta a ponta das rotas /api/orquestracao/* (DeepSeek falso determinístico, sem rede)."""

import asyncio
import json
import re
from typing import ClassVar

import pymupdf
from app.config import Settings
from app.db.seed import load_fixture
from app.main import create_app
from app.orquestracao.llm import Bruto, DeepSeekClient
from app.orquestracao.schemas import TURMA
from fastapi.testclient import TestClient

PNG_1X1 = (
    b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR\x00\x00\x00\x01\x00\x00\x00\x01"
    b"\x08\x02\x00\x00\x00\x90wS\xde\x00\x00\x00\x0cIDATx\x9cc\xf8\xcf\xc0"
    b"\x00\x00\x03\x01\x01\x00\xc9\xfe\x92\xef\x00\x00\x00\x00IEND\xaeB`\x82"
)

PESOS = {"ALUNO_01": (0.6, 1.0), "ALUNO_02": (0.3, 1.0), "ALUNO_03": (1.0, 0.4)}

RASCUNHO_FAKE = {
    "objetivo": "Resolver equações do 1º grau do tipo ax + b = c usando a ideia de equilíbrio.",
    "habilidades_bncc": ["EF07MA18"],
    "etapas": [
        {
            "etapa_id": "e1",
            "titulo": "Abertura com a balança do capítulo",
            "minutos": 10,
            "descricao": "O professor apresenta o exemplo da balança do livro didático.",
            "material": "Balança em equilíbrio: 2x + 4 = 12. Qual é o peso de cada caixa x?",
            "recursos": ["quadro", "livro_didatico"],
        },
        {
            "etapa_id": "e2",
            "titulo": "Operações inversas no quadro",
            "minutos": 15,
            "descricao": "Resolução passo a passo no quadro.",
            "material": "Exemplo resolvido: 3x - 6 = 9. Somamos 6 aos dois membros.",
            "recursos": ["quadro"],
        },
        {
            "etapa_id": "e3",
            "titulo": "Exercícios do capítulo em duplas",
            "minutos": 20,
            "descricao": "Os alunos resolvem os itens do livro didático em competição rápida.",
            "material": "Resolva no caderno: a) x + 7 = 15  b) 4x = 28  c) 2x + 5 = 11.",
            "recursos": ["quadro", "livro_didatico"],
        },
        {
            "etapa_id": "e4",
            "titulo": "Fechamento e conferência",
            "minutos": 5,
            "descricao": "Conferência substituindo o valor encontrado.",
            "material": "Substitua x na igualdade inicial para verificar se os dois lados batem.",
            "recursos": ["quadro"],
        },
    ],
}


def _texto_usuario(mensagens: list[dict]) -> str:
    c = mensagens[1]["content"]
    return c if isinstance(c, str) else c[0]["text"]


def _bloco(texto: str, tag: str):
    m = re.search(rf"<{tag}>\n(.*?)\n</{tag}>", texto, re.DOTALL)
    return json.loads(m.group(1)) if m else None


class FakeDeepSeek(DeepSeekClient):
    enviadas: ClassVar[list[tuple[str, str, list[dict]]]] = []
    tentativas_slides: ClassVar[int] = 0

    async def _completar(
        self,
        papel,
        cliente,
        modelo,
        mensagens,
        temperatura,
        raciocinio,
        max_tokens,
        timeout,
    ) -> Bruto:
        FakeDeepSeek.enviadas.append((papel, modelo, [dict(m) for m in mensagens]))
        await asyncio.sleep(0.01)
        texto = _texto_usuario(mensagens)
        sufixo = papel.split(":")[-1]

        if papel == "visao_sala":
            resp = {
                "total_cadeiras": 28,
                "grade_sugerida": {"cols": 6, "filas": 5},
                "celulas_sem_carteira": [],
                "estruturas": [
                    {
                        "tipo": "quadro",
                        "parede": "frente",
                        "trecho": "inteiro",
                        "descricao": "quadro branco",
                    },
                    {
                        "tipo": "janela",
                        "parede": "esquerda",
                        "trecho": "inteiro",
                        "ruido": "alto",
                        "descricao": "pátio externo",
                    },
                    {
                        "tipo": "porta",
                        "parede": "fundo",
                        "trecho": "fim",
                        "ruido": "medio",
                        "descricao": "corredor",
                    },
                ],
                "recursos_detectados": ["quadro"],
                "carteiras_moveis": True,
                "ancora_sugerida": {"col": 1, "fila": 1},
                "marcadores": [{"marcador": "A1", "posicao": {"col": 0, "fila": 3}}],
                "confianca": "media",
                "itens_observados": [
                    "Cerca de 28 cadeiras universitárias distribuídas em 5 fileiras.",
                    "Quadro branco ocupando a parede frontal.",
                    "Janelas amplas à esquerda voltadas para área externa.",
                ],
            }
        elif papel == "estruturador:TURMA":
            resp = {
                "nivel_medio": "Intermediário, iniciando equações do 1º grau.",
                "ritmo": "medio",
                "observacoes": ["Turma falante", "Cópia do quadro leva tempo"],
            }
        elif papel.startswith("estruturador:"):
            visao, ruido = PESOS.get(sufixo, (0.5, 0.5))
            resp = {
                "necessidades": [f"Perfil {sufixo}"],
                "forcas": ["Bom raciocínio visual"],
                "lacunas": [
                    {
                        "habilidade": "Inversão de sinais ao isolar x",
                        "evidencia": "2x + 5 = 11 virou 2x = 11 + 5",
                        "severidade": "alto",
                    }
                ],
                "cuidados": {
                    "pedagogico": ["Checklist curto de passos"],
                    "emocional": ["Sem exposição oral de surpresa"],
                    "ambiente": ["Longe de ruído intenso"],
                },
                "requisitos_espaciais": {
                    "sensivel_ruido": ruido >= 0.8,
                    "precisa_ancora": True,
                },
                "pesos_espaciais": {"visao": visao, "sens_ruido": ruido},
                "diretrizes_comunicacao": ["Frases curtas e literais"],
            }
        elif papel == "bncc_aula":
            resp = {"habilidades_bncc": ["EF07MA18"], "suposicoes": []}
        elif papel == "planejador":
            resp = RASCUNHO_FAKE
        elif papel == "r1:TURMA":
            resp = {
                "pontos_de_atrito": [
                    {
                        "etapa_id": "e3",
                        "trecho_exato": "competição rápida",
                        "motivo": "Aumenta o barulho coletivo",
                        "severidade": "medio",
                    }
                ],
                "riscos_de_ritmo": ["Cópia longa atrasa os exercícios"],
                "minutos_estimados": 56,
                "cobertura_bncc": [
                    {
                        "habilidade": "EF07MA18",
                        "coberta": True,
                        "etapa_ids": ["e1", "e2", "e3"],
                    }
                ],
                "pontos_positivos": [
                    {"etapa_id": "e1", "motivo": "Balança conecta com o livro"}
                ],
                "pedido": "Manter desafios curtos com menos cópia do quadro.",
            }
        elif papel.startswith("r1:"):
            resp = {
                "lacuna_mobilizada": "Inversão de sinais ao isolar x",
                "pontos_de_atrito": [
                    {
                        "etapa_id": "e2",
                        "trecho_exato": "Somamos 6 aos dois membros",
                        "motivo": "Troca o sinal quando faz direto de cabeça",
                        "severidade": "alto",
                    }
                ],
                "barreiras_espaciais": ["Ruído lateral da janela"],
                "alertas": [{"icone": "ruido", "texto": "Janela barulhenta ao lado"}],
                "fala_espacial": "O barulho ao lado atrapalha minha atenção no quadro.",
                "pontos_positivos": [
                    {"etapa_id": "e1", "motivo": "Esquema da balança ajuda"}
                ],
                "pedido": f"Checklist no quadro e carteira silenciosa para {sufixo}.",
            }
        elif papel.startswith("r2:"):
            mural = _bloco(texto, "mural")
            reacoes = [
                {
                    "para": outro,
                    "posicao": "conflita"
                    if {sufixo, outro} == {"ALUNO_02", TURMA}
                    else "apoia",
                    "motivo": f"{sufixo} avalia o pedido de {outro}",
                    "proposta": "Desafios curtos em duplas fixas sem corrida barulhenta.",
                }
                for outro in mural
            ]
            resp = {
                "reacoes": reacoes,
                "pedido_revisado": f"Pedido consolidado de {sufixo}.",
            }
        elif papel == "juiz":
            avaliados = [
                p["agente_id"]
                for p in _bloco(texto, "pareceres")
                if p["tipo"] == "aluno"
            ]
            lacunas = {p["agente_id"]: p["lacunas"] for p in _bloco(texto, "perfis")}
            replicas = _bloco(texto, "replicas") or []
            conflitos = sorted(
                {
                    tuple(sorted((r["agente_id"], x["para"])))
                    for r in replicas
                    for x in r["reacoes"]
                    if x["posicao"] == "conflita"
                }
            )
            assentos = {
                "ALUNO_03": (2, 0),
                "ANCORA": (3, 0),
                "ALUNO_01": (4, 0),
                "ALUNO_02": (3, 2),
            }
            resp = {
                "plano": {
                    "objetivo": "Resolver equações ax + b = c usando equilíbrio e operações inversas.",
                    "habilidades_bncc": ["EF07MA18"],
                    "etapas": [
                        {
                            "etapa_id": "p1",
                            "titulo": "Agenda e balança do capítulo",
                            "minutos": 10,
                            "descricao": "Escrever a agenda no quadro e explorar a balança 2x + 4 = 12.",
                            "recursos": ["quadro", "livro_didatico"],
                        },
                        {
                            "etapa_id": "p2",
                            "titulo": "Checklist de operações inversas",
                            "minutos": 15,
                            "descricao": "Resolver 3x - 6 = 9 destacando os sinais e numerando passos 1-2-3.",
                            "recursos": ["quadro"],
                        },
                        {
                            "etapa_id": "p3",
                            "titulo": "Prática em blocos curtos no livro",
                            "minutos": 20,
                            "descricao": "Duplas fixas resolvem blocos de 2 itens do livro com checagem rápida.",
                            "recursos": ["quadro", "livro_didatico"],
                        },
                        {
                            "etapa_id": "p4",
                            "titulo": "Substituição e fechamento escrito",
                            "minutos": 5,
                            "descricao": "Conferir a raiz na equação inicial por registro curto no caderno.",
                            "recursos": ["quadro"],
                        },
                    ],
                    "pre_avaliacao_compactacao": "Dois itens orais de 1 min para decidir quem já domina.",
                    "barreiras_previstas": {
                        "engajamento": [
                            "Aula longa sem meta visível dispersa o fundo da sala."
                        ],
                        "representacao": [
                            "Enunciado em bloco único de texto esconde a pergunta final."
                        ],
                        "acao_e_expressao": [
                            "Cópia extensa do quadro compete com a resolução."
                        ],
                        "sensorial_e_comunicacional": [
                            "Conversa paralela aumenta o ruído perto da janela."
                        ],
                    },
                    "camada_1_dua": {
                        "engajamento_opcoes": [
                            "Escolher entre o problema da cantina e o do recreio.",
                            "Meta do dia escrita no canto do quadro.",
                        ],
                        "representacao_opcoes": [
                            "Explicação oral com o esquema da balança no quadro.",
                            "Passo a passo numerado no livro e no quadro.",
                        ],
                        "acao_expressao_opcoes": [
                            "Resolver no caderno ou explicar o passo para a dupla.",
                            "Entregar a conferência por escrito ou oralmente ao professor.",
                        ],
                    },
                    "camada_2": {
                        "agrupamento_flexivel": "Duplas trocadas a cada bloco, formadas por afinidade de tarefa.",
                        "modelo_coensino_ou_papel_apoio": "Sem segundo docente: o apoio circula e devolve autonomia, sem ficar fixo em um aluno.",
                    },
                    "camada_3": {
                        "acomodacoes_ativas": [
                            "Checklist de três passos na carteira para isolar a incógnita.",
                            "Tempo estendido no bloco de prática, sem sair da aula.",
                        ],
                        "tecnologias_assistivas_e_caa": [
                            "Tabuada do livro aberta como consulta."
                        ],
                        "modificacoes_formais_pei_se_aplicavel": "",
                    },
                    "checklist_acessibilidade": {
                        "linguagem_simples": True,
                        "espacamento_tipografico_amplo": True,
                        "wcag_contraste_alt_legendas": True,
                    },
                    "avaliacao_formativa": {
                        "criterios_sucesso": [
                            "Monta a equação a partir do problema.",
                            "Isola a incógnita com operação inversa e confere o resultado.",
                        ],
                        "formatos_equivalentes_entrega": [
                            "Resolução escrita no caderno.",
                            "Explicação oral do passo a passo para a dupla.",
                        ],
                        "acomodacoes_na_avaliacao": [
                            "Leitura do enunciado pelo professor quando pedido."
                        ],
                    },
                    "monitoramento": {
                        "indicadores_reducao_barreiras": [
                            "Quantos alunos concluem o bloco de prática no tempo previsto.",
                            "Quantas vezes o enunciado precisa ser relido em voz alta.",
                        ],
                        "registro_pei_e_familia": "Registrar no acompanhamento quem usou o checklist e devolver à família no bilhete semanal.",
                    },
                },
                "ajustes_dua": [
                    {
                        "descricao": "Agenda no canto do quadro e passos 1-2-3 numerados.",
                        "etapa_ids": ["p1", "p2"],
                        "beneficiados": [*avaliados, TURMA],
                    }
                ],
                "micro_adaptacoes": [
                    {
                        "agente_id": a,
                        "itens": [
                            {
                                "etapa_id": "p3",
                                "acao": "Checagem discreta de 1 min na operação inversa no caderno.",
                                "minutos_professor": 2,
                                "lacunas": [x["id"] for x in lacunas.get(a, [])],
                            }
                        ],
                        "justificativa": "Cobre a lacuna de inversão de sinais sem recurso extra.",
                    }
                    for a in avaliados
                ],
                "conflitos_resolvidos": [
                    {
                        "agentes": list(par),
                        "tema": "Ritmo dos desafios em sala",
                        "decisao": "Blocos curtos com tempo fixo em duplas pré-combinadas, sem gritaria.",
                        "motivo": "Mantém engajamento da turma protegendo quem tem sensibilidade auditiva.",
                    }
                    for par in conflitos
                ],
                "vetos": [
                    {
                        "origem": "RASCUNHO",
                        "sugestao": "Competição aberta ruidosa entre fileiras",
                        "restricao_violada": "sensibilidade auditiva + ausência de mediador",
                        "motivo": "Eleva o ruído e trava parte da turma.",
                        "alternativa": "Meta curta em duplas fixas com conferência escrita.",
                    }
                ],
                "remanejamento": [
                    {
                        "id": k,
                        "para": {"col": c, "fila": f},
                        "motivo": "Reduz exposição ao ruído e aproxima do quadro.",
                        "fala_apos": "Daqui enxergo bem o quadro e consigo focar.",
                    }
                    for k, (c, f) in assentos.items()
                    if k in avaliados or k == "ANCORA"
                ],
                "metas_atividade": ["Isolar x em ax + b = c com operações inversas"],
            }
        elif papel == "slides_base":
            FakeDeepSeek.tentativas_slides += 1
            # Na 1ª tentativa simula vazamento de pseudônimo no slide para testar o bloqueio determinístico!
            proibido = " para ALUNO_01" if FakeDeepSeek.tentativas_slides == 1 else ""
            resp = {
                "titulo_deck": "Equações do 1º Grau: Equilíbrio e Operações Inversas",
                "objetivo_apresentacao": "Guiar a compreensão visual e algébrica de ax + b = c.",
                "fonte_conteudo_base": "Estruturado a partir do Capítulo 4 enviado pelo professor (balança e 2x + 4 = 12).",
                "diretrizes_visuais_dua": [
                    "Máximo de 3 linhas curtas por lâmina, sem blocos densos.",
                    "Cores distintas para a operação inversa aplicada nos dois membros.",
                ],
                "laminas": [
                    {
                        "numero": 1,
                        "etapa_id": "p1",
                        "titulo": f"Agenda da Aula e Ideia de Equilíbrio{proibido}",
                        "tempo_min": 5,
                        "layout_sugerido": "abertura_agenda",
                        "topicos_slide": [
                            "1. Ideia da balança (10 min)",
                            "2. Passo a passo (15 min)",
                            "3. Prática no livro (20 min)",
                        ],
                        "elemento_visual": "Régua horizontal com os 4 blocos da aula.",
                        "exemplo_ou_exercicio": "",
                        "modo_quadro_sem_projetor": "Escrever a agenda em 3 linhas no canto esquerdo do quadro.",
                        "notas_fala_professor": "Apresente a sequência antes de iniciar o conteúdo.",
                    },
                    {
                        "numero": 2,
                        "etapa_id": "p1",
                        "titulo": "A Balança em Equilíbrio: 2x + 4 = 12",
                        "tempo_min": 5,
                        "layout_sugerido": "conceito_esquema",
                        "topicos_slide": [
                            "Prato esquerdo: 2 caixas x + 4 unidades",
                            "Prato direito: 12 unidades",
                            "Pergunta final: quanto vale 1 caixa x?",
                        ],
                        "elemento_visual": "Desenho de balança de dois pratos com caixas iguais para x.",
                        "exemplo_ou_exercicio": "2x + 4 = 12",
                        "modo_quadro_sem_projetor": "Desenhar dois pratos simples ligados pelo sinal '='.",
                        "notas_fala_professor": "Leia a pergunta final antes de iniciar qualquer conta.",
                    },
                    {
                        "numero": 3,
                        "etapa_id": "p2",
                        "titulo": "Checklist de Resolução: 3x - 6 = 9",
                        "tempo_min": 15,
                        "layout_sugerido": "exemplo_passo_a_passo",
                        "topicos_slide": [
                            "Passo 1: Somar 6 nos dois lados -> 3x = 15",
                            "Passo 2: Dividir os dois lados por 3 -> x = 5",
                            "Passo 3: Conferir 3(5) - 6 = 9",
                        ],
                        "elemento_visual": "Setas indicando '+6' e '÷3' simultaneamente nos dois membros.",
                        "exemplo_ou_exercicio": "3x - 6 = 9",
                        "modo_quadro_sem_projetor": "Resolver em coluna única numerando 1, 2 e 3.",
                        "notas_fala_professor": "Destaque que o sinal muda porque aplicamos a operação inversa.",
                    },
                    {
                        "numero": 4,
                        "etapa_id": "p3",
                        "titulo": "Prática Guiada em Dois Blocos",
                        "tempo_min": 20,
                        "layout_sugerido": "pratica_guiada",
                        "topicos_slide": [
                            "Bloco A (8 min): x + 7 = 15 e 4x = 28",
                            "Checagem rápida no caderno",
                            "Bloco B (10 min): 2x + 5 = 11",
                        ],
                        "elemento_visual": "Dois quadros separados com espaço para cada etapa intermediária.",
                        "exemplo_ou_exercicio": "a) x + 7 = 15  b) 4x = 28  c) 2x + 5 = 11",
                        "modo_quadro_sem_projetor": "Indicar a página do livro e escrever apenas a), b) e c).",
                        "notas_fala_professor": "Circule após o Bloco A para validar a inversão de sinal.",
                    },
                    {
                        "numero": 5,
                        "etapa_id": "p4",
                        "titulo": "Conferência da Solução",
                        "tempo_min": 5,
                        "layout_sugerido": "fechamento_checagem",
                        "topicos_slide": [
                            "Substitua o valor encontrado no lugar de x",
                            "Calcule o lado esquerdo e compare com o direito",
                        ],
                        "elemento_visual": "Caixa de verificação: Lado A = Lado B.",
                        "exemplo_ou_exercicio": "Para 2x + 5 = 11 e x = 3: 2(3) + 5 = 11",
                        "modo_quadro_sem_projetor": "Escrever a verificação 2(3) + 5 = 11 ao lado do exemplo.",
                        "notas_fala_professor": "Peça registro curto no caderno, sem chamada oral surpresa.",
                    },
                ],
            }
        else:
            raise AssertionError(f"Papel inesperado: {papel}")

        return Bruto(
            texto=json.dumps(resp, ensure_ascii=False),
            modelo=modelo,
            tokens_entrada=120,
            tokens_saida=90,
            custo_usd=0.0002,
        )


def _criar_cliente(tmp_path):
    FakeDeepSeek.enviadas = []
    FakeDeepSeek.tentativas_slides = 0
    settings = Settings(
        _env_file=None,
        database_path=tmp_path / "orq.sqlite",
        llm_api_key="chave-ficticia-teste",
        llm_backoff_s=0.0,
    )
    app = create_app(settings)
    app.state.orquestracao_jobs.client_factory = FakeDeepSeek
    return app


def _consumir_sse(texto: str) -> list[dict]:
    eventos = []
    for bloco_ev in texto.strip().split("\n\n"):
        for linha in bloco_ev.splitlines():
            if linha.startswith("data: "):
                eventos.append(json.loads(linha[6:]))
    return eventos


def _sem_canarios(texto: str) -> None:
    canarios = load_fixture("pii_canaries.json")
    dobrado = texto.casefold()
    for valores in canarios.values():
        if isinstance(valores, list):
            for c in valores:
                assert c.casefold() not in dobrado, f"Canário vazou: {c}"


def test_status_usa_deepseek_em_todos_os_contextos(tmp_path):
    app = _criar_cliente(tmp_path)
    with TestClient(app) as client:
        r = client.get("/api/orquestracao/status")
        assert r.status_code == 200
        dados = r.json()
        assert dados["deepseek_ativo"] is True
        assert "deepseek" in dados["modelo_rapido"]
        assert "deepseek" in dados["modelo_visao"]
        assert "deepseek" in dados["modelo_juiz"]
        assert "claude" not in json.dumps(dados).lower()
        assert "matematica" in dados["disciplinas_catalogo_bncc"]


def test_analise_visual_da_sala_e_contagem_de_cadeiras(tmp_path):
    app = _criar_cliente(tmp_path)
    canario_escola = load_fixture("pii_canaries.json")["orgs"][0]
    with TestClient(app) as client:
        # Sem a conferência de sala vazia, a imagem não chega ao provedor
        sem_conferencia = client.post(
            "/api/orquestracao/salas/analisar-imagens",
            files=[("imagens", ("sala_frente.png", PNG_1X1, "image/png"))],
        )
        assert sem_conferencia.status_code == 409
        assert sem_conferencia.json()["code"] == "PRIVACY_REVIEW_REQUIRED"
        assert not FakeDeepSeek.enviadas

        # Rejeita arquivo que não é imagem
        invalido = client.post(
            "/api/orquestracao/salas/analisar-imagens",
            data={"sala_sem_pessoas": "true"},
            files=[("imagens", ("nota.txt", b"nao e imagem", "text/plain"))],
        )
        assert invalido.status_code == 415

        ok = client.post(
            "/api/orquestracao/salas/analisar-imagens",
            data={
                "observacao_professor": f"Sala da {canario_escola}, janela para o pátio.",
                "sala_sem_pessoas": "true",
            },
            files=[("imagens", ("sala_frente.png", PNG_1X1, "image/png"))],
        )
        assert ok.status_code == 200
        analise = ok.json()["analise"]
        # 28 cadeiras reconciliadas em grade 6x5 -> 2 células marcadas sem carteira
        assert analise["total_cadeiras"] == 28
        assert analise["grade_sugerida"] == {"cols": 6, "filas": 5}
        assert len(analise["celulas_sem_carteira"]) == 2
        assert analise["recursos_detectados"] == ["quadro"]
        _sem_canarios(json.dumps(FakeDeepSeek.enviadas, ensure_ascii=False))


def test_extracao_conteudo_base_pdf_e_txt(tmp_path):
    app = _criar_cliente(tmp_path)
    canario_cpf = load_fixture("pii_canaries.json")["cpfs"][0]
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text(
        (72, 72),
        f"Capítulo 4 — Equações do 1º Grau\nBalança: 2x + 4 = 12. Autor CPF {canario_cpf}.",
    )
    pdf_bytes = doc.tobytes()
    doc.close()

    with TestClient(app) as client:
        r_pdf = client.post(
            "/api/orquestracao/conteudos-base/extrair",
            files={"arquivo": ("capitulo4.pdf", pdf_bytes, "application/pdf")},
        )
        assert r_pdf.status_code == 200
        conteudo_pdf = r_pdf.json()["conteudo"]
        assert conteudo_pdf["total_paginas"] == 1
        assert "2x + 4 = 12" in conteudo_pdf["texto_limpo"]
        _sem_canarios(json.dumps(conteudo_pdf, ensure_ascii=False))

        r_txt = client.post(
            "/api/orquestracao/conteudos-base/extrair",
            files={
                "arquivo": (
                    "capitulo.md",
                    "Equações lineares\nExemplo: 3x - 6 = 9".encode(),
                    "text/markdown",
                )
            },
        )
        assert r_txt.status_code == 200
        assert "3x - 6 = 9" in r_txt.json()["conteudo"]["texto_limpo"]


def test_jornada_completa_orquestracao_com_capitulo_base_e_slides(tmp_path):
    app = _criar_cliente(tmp_path)
    canarios = load_fixture("pii_canaries.json")
    with TestClient(app) as client:
        # 1. Professor envia formulário da turma, sala confirmada (28 cadeiras) e 3 alunos
        payload_turma = {
            "nome": "7º Ano B",
            "serie": "7º ano EF",
            "total_alunos": 35,
            "duracao_min": 50,
            "mediador": False,
            "recursos": ["quadro", "livro_didatico"],
            "nivel_ruido_base": "medio",
            "descricao_turma": f"Turma da {canarios['orgs'][0]} iniciando equações lineares.",
            "dinamica_sala": "Turma participativa, conversa bastante no fundo e não tem cópias impressas.",
            "sala": {
                "total_cadeiras": 28,
                "grade": {"cols": 6, "filas": 5},
                "estruturas": [
                    {
                        "tipo": "quadro",
                        "parede": "frente",
                        "trecho": "inteiro",
                        "descricao": "quadro branco",
                    },
                    {
                        "tipo": "janela",
                        "parede": "esquerda",
                        "trecho": "inteiro",
                        "ruido": "alto",
                        "descricao": "pátio",
                    },
                    {
                        "tipo": "porta",
                        "parede": "fundo",
                        "trecho": "fim",
                        "ruido": "medio",
                        "descricao": "corredor",
                    },
                ],
                "celulas_bloqueadas": [],
                "carteiras_moveis": True,
                "ancora": {"col": 1, "fila": 1},
                "origem_layout": "foto_confirmada",
            },
            "quantidade_com_especificidade": 3,
            "alunos": [
                {
                    "descricao": f"Aluno: {canarios['names'][0]}, CPF {canarios['cpfs'][0]}. Raciocínio rápido, perde foco perto da janela e erra sinal ao isolar x.",
                    "posicao": {"col": 0, "fila": 3},
                },
                {
                    "descricao": f"Estudante: {canarios['names'][1]}. Sensibilidade auditiva perto da porta, precisa de agenda previsível e linguagem literal.",
                    "posicao": {"col": 3, "fila": 4},
                },
                {
                    "descricao": "Troca símbolos parecidos copiando de longe, precisa da primeira fileira e colega-âncora.",
                    "posicao": {"col": 2, "fila": 4},
                },
            ],
        }
        criada = client.post("/api/orquestracao/turmas", json=payload_turma)
        assert criada.status_code == 201
        turma = criada.json()["turma"]
        turma_id = turma["id"]
        assert turma["sala"]["total_cadeiras"] == 28
        assert turma["mapa_espacial"]["cadeiras_disponiveis"] == 28
        assert len(turma["sala"]["celulas_bloqueadas"]) == 2
        assert len(turma["alunos"]) == 3
        _sem_canarios(json.dumps(turma, ensure_ascii=False))

        # 2. Professor ajusta confirmação de cadeiras (de 28 para 30) via PUT
        ajuste = client.put(
            f"/api/orquestracao/turmas/{turma_id}/sala",
            json={
                "sala": turma["sala"]
                | {"total_cadeiras": 30, "celulas_bloqueadas": []},
                "posicoes_alunos": {"ALUNO_02": {"col": 5, "fila": 4}},
            },
        )
        assert ajuste.status_code == 200
        assert ajuste.json()["turma"]["sala"]["total_cadeiras"] == 30
        assert ajuste.json()["turma"]["mapa_espacial"]["cadeiras_disponiveis"] == 30

        # 3. Professor inicia aula com disciplina, assunto e capítulo base do livro
        capitulo = (
            "Capítulo 4 — Equações do 1º grau com uma incógnita.\n"
            "Uma equação é uma sentença matemática aberta expressa por uma igualdade. "
            "Exemplo da balança: 2x + 4 = 12. Exercícios: x + 7 = 15, 4x = 28, 2x + 5 = 11."
        )
        iniciada = client.post(
            f"/api/orquestracao/turmas/{turma_id}/aulas",
            json={
                "disciplina": "Matemática",
                "assunto": "Equações do primeiro grau",
                "titulo_conteudo_base": "Capítulo 4 — Livro do 7º Ano",
                "conteudo_base": capitulo,
                "rodadas": 2,
            },
        )
        assert iniciada.status_code == 202
        aula_id = iniciada.json()["aula_id"]

        # 4. Acompanha todo o processo via SSE até CONCLUIDA
        with client.stream(
            "GET", f"/api/orquestracao/aulas/{aula_id}/eventos"
        ) as resp_sse:
            assert resp_sse.status_code == 200
            eventos = _consumir_sse("".join(resp_sse.iter_text()))
        tipos = {ev["tipo"] for ev in eventos}
        assert {
            "RASCUNHO_PRONTO",
            "AGENTE_PARECER",
            "MURAL_PUBLICADO",
            "AGENTE_REPLICA",
            "JUIZ_PRONTO",
            "SLIDES_PRONTOS",
            "CONCLUIDA",
        } <= tipos

        # 5. Confere o resultado completo e os documentos exportáveis (plano + slides base)
        aula = client.get(f"/api/orquestracao/aulas/{aula_id}").json()
        assert aula["status"] == "CONCLUIDA"
        assert aula["possui_conteudo_base"] is True
        assert len(aula["pareceres"]) == 4
        assert len(aula["replicas"]) == 4
        assert (
            aula["remanejamento"]["atrito_medio_depois"]
            < aula["remanejamento"]["atrito_medio_antes"]
        )
        assert aula["remanejamento"]["criticos_depois"] == 0
        assert aula["documento_slides"] is not None
        assert len(aula["documento_slides"]["laminas"]) == 5
        # A 1ª tentativa dos slides continha 'ALUNO_01' e foi bloqueada pelo validador determinístico
        assert FakeDeepSeek.tentativas_slides == 2

        # Confere que o Planejador e o Gerador de Slides receberam o capítulo do livro
        msg_planejador = next(
            m for p, _, m in FakeDeepSeek.enviadas if p == "planejador"
        )
        assert "2x + 4 = 12" in _texto_usuario(msg_planejador)
        msg_slides = next(m for p, _, m in FakeDeepSeek.enviadas if p == "slides_base")
        assert "2x + 4 = 12" in _texto_usuario(msg_slides)

        # Exportações Markdown do plano e do documento base de slides
        md_plano = client.get(f"/api/orquestracao/aulas/{aula_id}/plano.md")
        assert md_plano.status_code == 200
        assert "Plano de Aula em DUA" in md_plano.text
        # O documento do professor usa rótulos legíveis, não os enums internos
        assert "livro_didatico" not in md_plano.text
        assert "Livro didático por aluno" in md_plano.text
        # A habilidade da BNCC vem explicada em português, sem exigir consulta ao documento
        assert "EF07MA18" in md_plano.text
        assert "Montar e resolver equações do 1º grau" in md_plano.text

        md_slides = client.get(f"/api/orquestracao/aulas/{aula_id}/roteiro-slides.md")
        assert md_slides.status_code == 200
        assert "Documento Base para Geração de Slides" in md_slides.text
        assert "Lâmina 2: A Balança em Equilíbrio: 2x + 4 = 12" in md_slides.text

        # Nenhum canário em qualquer payload enviado à IA ou retornado pela API
        _sem_canarios(json.dumps(FakeDeepSeek.enviadas, ensure_ascii=False))
        _sem_canarios(json.dumps(aula, ensure_ascii=False))
        _sem_canarios(md_plano.text)
        _sem_canarios(md_slides.text)


def _payload_turma() -> dict:
    return {
        "nome": "7º Ano C",
        "serie": "7º ano EF",
        "total_alunos": 32,
        "duracao_min": 50,
        "mediador": False,
        "recursos": ["quadro", "livro_didatico"],
        "nivel_ruido_base": "medio",
        "descricao_turma": "Turma iniciando equações do 1º grau.",
        "dinamica_sala": "Conversa bastante no fundo; cópia do quadro demora.",
        "sala": {
            "total_cadeiras": 30,
            "grade": {"cols": 6, "filas": 5},
            "estruturas": [
                {
                    "tipo": "quadro",
                    "parede": "frente",
                    "trecho": "inteiro",
                    "descricao": "quadro branco",
                },
                {
                    "tipo": "janela",
                    "parede": "esquerda",
                    "trecho": "inteiro",
                    "ruido": "alto",
                    "descricao": "pátio",
                },
            ],
            "celulas_bloqueadas": [],
            "carteiras_moveis": True,
            "ancora": {"col": 1, "fila": 1},
            "origem_layout": "foto_confirmada",
        },
        "quantidade_com_especificidade": 1,
        "alunos": [
            {
                "descricao": "Raciocínio rápido, erra o sinal ao isolar x e perde o foco perto da janela.",
                "posicao": {"col": 0, "fila": 3},
            }
        ],
    }


def _criar_turma_minima(client) -> str:
    criada = client.post("/api/orquestracao/turmas", json=_payload_turma())
    assert criada.status_code == 201, criada.text
    return criada.json()["turma"]["id"]


def test_sugestoes_bncc_em_linguagem_de_professor(tmp_path):
    app = _criar_cliente(tmp_path)
    with TestClient(app) as client:
        r = client.get(
            "/api/orquestracao/bncc/sugestoes",
            params={
                "disciplina": "Matemática",
                "serie": "7º ano EF",
                "assunto": "Equações do primeiro grau",
            },
        )
        assert r.status_code == 200
        dados = r.json()
        assert dados["unidade_tematica"] == "Álgebra"
        assert dados["sugestoes"][0]["codigo"] == "EF07MA18"
        primeira = dados["sugestoes"][0]
        # O professor recebe explicação em português, não só o código
        assert primeira["para_o_professor"].startswith("Montar e resolver equações")
        assert primeira["objeto"] == "Equações polinomiais de 1º grau"
        assert "7º ano" in primeira["motivo"]
        assert 0 < primeira["aderencia"] <= 100
        # A sugestão é determinística: nenhum modelo foi chamado
        assert FakeDeepSeek.enviadas == []

        # Assunto fora do catálogo não inventa habilidade
        fora = client.get(
            "/api/orquestracao/bncc/sugestoes",
            params={
                "disciplina": "Matemática",
                "serie": "7º ano EF",
                "assunto": "frações",
            },
        )
        assert fora.status_code == 200
        assert fora.json()["sugestoes"] == []
        assert "Nenhuma habilidade casou" in fora.json()["aviso"]

        # Disciplina sem catálogo explica que o plano segue e a habilidade fica em dúvida
        sem_catalogo = client.get(
            "/api/orquestracao/bncc/sugestoes",
            params={
                "disciplina": "História",
                "serie": "7º ano EF",
                "assunto": "Brasil colônia",
            },
        )
        assert sem_catalogo.status_code == 200
        assert sem_catalogo.json()["sugestoes"] == []
        assert "não há catálogo" in sem_catalogo.json()["aviso"]


def test_habilidades_confirmadas_pelo_professor_dispensam_busca_na_bncc(tmp_path):
    app = _criar_cliente(tmp_path)
    with TestClient(app) as client:
        turma_id = _criar_turma_minima(client)

        # Código que não existe no catálogo é recusado antes de gastar chamada
        invalida = client.post(
            f"/api/orquestracao/turmas/{turma_id}/aulas",
            json={
                "disciplina": "Matemática",
                "assunto": "Equações do primeiro grau",
                "habilidades_escolhidas": ["EF07MA99"],
                "rodadas": 1,
            },
        )
        assert invalida.status_code == 422
        assert "EF07MA99" in invalida.json()["message"]

        iniciada = client.post(
            f"/api/orquestracao/turmas/{turma_id}/aulas",
            json={
                "disciplina": "Matemática",
                "assunto": "Equações do primeiro grau",
                "habilidades_escolhidas": ["EF07MA18"],
                "rodadas": 1,
            },
        )
        assert iniciada.status_code == 202
        aula_id = iniciada.json()["aula_id"]

        with client.stream(
            "GET", f"/api/orquestracao/aulas/{aula_id}/eventos"
        ) as resp_sse:
            assert resp_sse.status_code == 200
            eventos = _consumir_sse("".join(resp_sse.iter_text()))
        assert eventos[-1]["tipo"] == "CONCLUIDA"

        aula = client.get(f"/api/orquestracao/aulas/{aula_id}").json()
        assert aula["habilidades_escolhidas"] == ["EF07MA18"]
        assert aula["habilidades_bncc"] == ["EF07MA18"]
        # Sem a confirmação do professor, o modelo seria chamado para escolher a habilidade
        assert all(p != "bncc_aula" for p, _, _ in FakeDeepSeek.enviadas)


def test_remocao_de_turma_e_aula_orquestradas(tmp_path):
    app = _criar_cliente(tmp_path)
    with TestClient(app) as client:
        turma_id = _criar_turma_minima(client)

        aulas = []
        for _ in range(2):
            iniciada = client.post(
                f"/api/orquestracao/turmas/{turma_id}/aulas",
                json={
                    "disciplina": "Matemática",
                    "assunto": "Equações do primeiro grau",
                    "rodadas": 1,
                },
            )
            assert iniciada.status_code == 202, iniciada.text
            aulas.append(iniciada.json()["aula_id"])

        # Remove uma aula isolada; a turma continua
        removida_aula = client.delete(f"/api/orquestracao/aulas/{aulas[0]}")
        assert removida_aula.status_code == 200
        assert removida_aula.json()["deleted"] is True
        assert client.get(f"/api/orquestracao/aulas/{aulas[0]}").status_code == 404
        assert client.get(f"/api/orquestracao/turmas/{turma_id}").status_code == 200

        # Remove a turma; a aula restante some junto
        removida_turma = client.delete(f"/api/orquestracao/turmas/{turma_id}")
        assert removida_turma.status_code == 200
        assert removida_turma.json()["deleted"] is True
        assert client.get(f"/api/orquestracao/turmas/{turma_id}").status_code == 404
        assert client.get(f"/api/orquestracao/aulas/{aulas[1]}").status_code == 404

        # Remoção repetida não existe mais
        assert client.delete(f"/api/orquestracao/turmas/{turma_id}").status_code == 404
        assert client.delete(f"/api/orquestracao/aulas/{aulas[1]}").status_code == 404


class FakeJuizComGuardrail(FakeDeepSeek):
    """Na 1ª saída do Juiz propõe currículo paralelo; o código deve devolver o erro."""

    tentativas_juiz: ClassVar[int] = 0

    async def _completar(self, *args, **kwargs) -> Bruto:
        bruto = await super()._completar(*args, **kwargs)
        papel = args[0]
        if papel == "juiz":
            FakeJuizComGuardrail.tentativas_juiz += 1
            if FakeJuizComGuardrail.tentativas_juiz == 1:
                bruto.texto = bruto.texto.replace(
                    "Monta a equação a partir do problema.",
                    "Versão simplificada da atividade para quem tem dificuldade.",
                )
        return bruto


def test_guardrail_de_inclusao_devolve_erro_ao_juiz(tmp_path):
    app = _criar_cliente(tmp_path)
    app.state.orquestracao_jobs.client_factory = FakeJuizComGuardrail
    with TestClient(app) as client:
        turma_id = _criar_turma_minima(client)
        iniciada = client.post(
            f"/api/orquestracao/turmas/{turma_id}/aulas",
            json={
                "disciplina": "Matemática",
                "assunto": "Equações do primeiro grau",
                "habilidades_escolhidas": ["EF07MA18"],
                "rodadas": 1,
            },
        )
        assert iniciada.status_code == 202
        aula_id = iniciada.json()["aula_id"]
        with client.stream(
            "GET", f"/api/orquestracao/aulas/{aula_id}/eventos"
        ) as resp_sse:
            eventos = _consumir_sse("".join(resp_sse.iter_text()))
        assert eventos[-1]["tipo"] == "CONCLUIDA"

        # A primeira saída foi recusada e o Juiz refez: duas chamadas ao Juiz
        assert FakeJuizComGuardrail.tentativas_juiz >= 2
        aula = client.get(f"/api/orquestracao/aulas/{aula_id}").json()
        plano = aula["juiz"]["plano"]
        assert "Versão simplificada" not in json.dumps(plano, ensure_ascii=False)
        # O plano final segue a estrutura do documento de inclusão
        assert plano["camada_1_dua"]["engajamento_opcoes"]
        assert plano["camada_2"]["agrupamento_flexivel"]
        assert plano["avaliacao_formativa"]["formatos_equivalentes_entrega"]
        assert len(plano["monitoramento"]["indicadores_reducao_barreiras"]) >= 2


def test_roteiro_pdf_validacao_e_pedido_de_ajustes(tmp_path):
    app = _criar_cliente(tmp_path)
    with TestClient(app) as client:
        turma_id = _criar_turma_minima(client)
        roteiro = (
            "1) Retomar a balança do capítulo.\n"
            "2) Resolver 2x + 4 = 12 no quadro, passo a passo.\n"
            "3) Duplas resolvem x + 7 = 15 e 4x = 28 no livro.\n"
            "4) Fechar conferindo a substituição."
        )
        iniciada = client.post(
            f"/api/orquestracao/turmas/{turma_id}/aulas",
            json={
                "disciplina": "Matemática",
                "assunto": "Equações do primeiro grau",
                "roteiro_basico": roteiro,
                "habilidades_escolhidas": ["EF07MA18"],
                "rodadas": 1,
            },
        )
        assert iniciada.status_code == 202
        aula_id = iniciada.json()["aula_id"]

        # O roteiro do professor chega ao Planejador e ao Juiz
        with client.stream(
            "GET", f"/api/orquestracao/aulas/{aula_id}/eventos"
        ) as resp_sse:
            eventos = _consumir_sse("".join(resp_sse.iter_text()))
        assert eventos[-1]["tipo"] == "CONCLUIDA"
        msg_planejador = next(
            m for p, _, m in FakeDeepSeek.enviadas if p == "planejador"
        )
        assert "Retomar a balança do capítulo" in _texto_usuario(msg_planejador)
        msg_juiz = next(m for p, _, m in FakeDeepSeek.enviadas if p == "juiz")
        assert "Duplas resolvem x + 7 = 15" in _texto_usuario(msg_juiz)

        aula = client.get(f"/api/orquestracao/aulas/{aula_id}").json()
        assert aula["roteiro_basico"].startswith("1) Retomar")
        assert aula["validada_em"] is None

        # Plano em PDF para o professor
        pdf = client.get(f"/api/orquestracao/aulas/{aula_id}/plano.pdf")
        assert pdf.status_code == 200
        assert pdf.headers["content-type"] == "application/pdf"
        assert pdf.content.startswith(b"%PDF-")
        assert len(pdf.content) > 3000
        texto_pdf = "".join(
            pagina.get_text()
            for pagina in pymupdf.open(stream=pdf.content, filetype="pdf")
        )
        assert "Plano de Aula Inclusivo" in texto_pdf
        assert "Camada 1" in texto_pdf
        assert "Monitoramento" in texto_pdf

        # Professor valida o plano
        validada = client.post(f"/api/orquestracao/aulas/{aula_id}/validar")
        assert validada.status_code == 200
        assert validada.json()["aula"]["validada_em"] is not None

        # Professor pede ajustes: nova versão herda a aula base e leva o pedido ao Juiz
        revisao = client.post(
            f"/api/orquestracao/aulas/{aula_id}/revisoes",
            json={
                "ajustes": "Quero mais tempo no bloco de prática e menos cópia do quadro.",
                "rodadas": 1,
            },
        )
        assert revisao.status_code == 202
        nova_id = revisao.json()["aula_id"]
        assert revisao.json()["aula_base_id"] == aula_id
        with client.stream(
            "GET", f"/api/orquestracao/aulas/{nova_id}/eventos"
        ) as resp_sse:
            eventos_nova = _consumir_sse("".join(resp_sse.iter_text()))
        assert eventos_nova[-1]["tipo"] == "CONCLUIDA"

        msg_juiz_revisao = [m for p, _, m in FakeDeepSeek.enviadas if p == "juiz"][-1]
        texto_revisao = _texto_usuario(msg_juiz_revisao)
        assert "menos cópia do quadro" in texto_revisao
        assert "plano_anterior" in texto_revisao

        nova = client.get(f"/api/orquestracao/aulas/{nova_id}").json()
        assert nova["aula_base_id"] == aula_id
        assert nova["ajustes_professor"].startswith("Quero mais tempo")
        assert nova["juiz"]["plano"]["camada_1_dua"]["representacao_opcoes"]


def test_material_de_avaliacao_reaproveita_o_documento_de_slides(tmp_path):
    app = _criar_cliente(tmp_path)
    with TestClient(app) as client:
        turma_id = _criar_turma_minima(client)
        iniciada = client.post(
            f"/api/orquestracao/turmas/{turma_id}/aulas",
            json={
                "disciplina": "Matemática",
                "assunto": "Equações do primeiro grau",
                "habilidades_escolhidas": ["EF07MA18"],
                "rodadas": 1,
            },
        )
        assert iniciada.status_code == 202
        aula_id = iniciada.json()["aula_id"]
        with client.stream(
            "GET", f"/api/orquestracao/aulas/{aula_id}/eventos"
        ) as resp_sse:
            eventos = _consumir_sse("".join(resp_sse.iter_text()))
        assert eventos[-1]["tipo"] == "CONCLUIDA"

        antes = client.get("/api/lessons").json()["total"]
        material = client.post(
            f"/api/orquestracao/aulas/{aula_id}/material-avaliacao"
        )
        assert material.status_code == 200, material.text
        lesson = material.json()["lesson"]
        assert lesson["filename"] == f"plano-{aula_id}.md"
        assert lesson["total_pages"] >= 4
        assert all(pagina["sanitized_text"].strip() for pagina in lesson["pages"])
        assert lesson["anonymization_audit_id"] is None
        _sem_canarios(json.dumps(lesson, ensure_ascii=False))

        # Repetir o pedido reaproveita o mesmo material, sem duplicar a aula.
        repetido = client.post(
            f"/api/orquestracao/aulas/{aula_id}/material-avaliacao"
        )
        assert repetido.status_code == 200
        assert repetido.json()["lesson"]["id"] == lesson["id"]
        depois = client.get("/api/lessons").json()["total"]
        assert depois == antes + 1

        # A aula ainda não concluída não gera material.
        outra = client.post(
            f"/api/orquestracao/turmas/{turma_id}/aulas",
            json={"disciplina": "Matemática", "assunto": "Frações", "rodadas": 1},
        )
        assert outra.status_code == 202
        cedo = client.post(
            f"/api/orquestracao/aulas/{outra.json()['aula_id']}/material-avaliacao"
        )
        assert cedo.status_code == 409
