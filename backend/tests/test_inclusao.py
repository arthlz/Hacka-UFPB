"""Testes das regras de inclusão conferidas por código (sem rede)."""

import pytest
from app.orquestracao.inclusao import violacoes_de_inclusao
from app.orquestracao.schemas import (
    AvaliacaoFormativa,
    Camada1DUA,
    Camada2,
    Camada3,
    EtapaPlano,
    Monitoramento,
    PlanoAula,
    Restricoes,
)

RESTRICOES = Restricoes(
    total_alunos=36,
    alunos_sem_especificidade=33,
    duracao_min=50,
    recursos=["quadro", "livro_didatico"],
    mediador=False,
    nivel_ruido_base="medio",
    teto_minutos_professor=6,
    total_cadeiras=30,
)


def _plano(**mudancas) -> PlanoAula:
    base = {
        "objetivo": "Compreender a igualdade entre os dois membros e isolar a incógnita.",
        "habilidades_bncc": ["EF07MA18"],
        "etapas": [
            EtapaPlano(
                etapa_id="e1",
                titulo="Retomada da balança",
                minutos=10,
                descricao="Professor retoma o esquema da balança no quadro.",
                recursos=["quadro"],
            ),
            EtapaPlano(
                etapa_id="e2",
                titulo="Passo a passo",
                minutos=15,
                descricao="Resolução de 2x + 4 = 12 com operações inversas.",
                recursos=["quadro"],
            ),
            EtapaPlano(
                etapa_id="e3",
                titulo="Prática em duplas",
                minutos=25,
                descricao="Duplas resolvem os itens do livro e conferem a substituição.",
                recursos=["livro_didatico"],
            ),
        ],
        "camada_1_dua": Camada1DUA(
            engajamento_opcoes=["Escolher entre o problema da cantina e o do recreio."],
            representacao_opcoes=[
                "Explicação oral com o esquema da balança no quadro."
            ],
            acao_expressao_opcoes=[
                "Resolver no caderno ou explicar o passo para a dupla."
            ],
        ),
        "camada_2": Camada2(
            agrupamento_flexivel="Duplas trocadas a cada bloco, por afinidade de tarefa.",
            modelo_coensino_ou_papel_apoio=(
                "Sem segundo docente; o apoio circula e devolve autonomia."
            ),
        ),
        "avaliacao_formativa": AvaliacaoFormativa(
            criterios_sucesso=["Monta a equação a partir do problema."],
            formatos_equivalentes_entrega=[
                "Resolução escrita no caderno.",
                "Explicação oral do passo a passo.",
            ],
        ),
        "monitoramento": Monitoramento(
            indicadores_reducao_barreiras=[
                "Quantos concluem o bloco de prática no tempo previsto.",
                "Quantas vezes o enunciado precisa ser relido.",
            ],
            registro_pei_e_familia=(
                "Registrar no acompanhamento e devolver à família no bilhete semanal."
            ),
        ),
    }
    base.update(mudancas)
    return PlanoAula(**base)


def test_plano_valido_passa_sem_erro():
    assert violacoes_de_inclusao(_plano(), RESTRICOES) == []


def test_negacao_de_guardrail_nao_bloqueia():
    plano = _plano(
        camada_2=Camada2(
            agrupamento_flexivel="Os agrupamentos não são formados por nível ou dificuldade.",
            modelo_coensino_ou_papel_apoio=(
                "Nunca retirar o aluno da aula para atendimento; o apoio ocorre em tempo adicional. "
                "Evitar versão simplificada do conteúdo."
            ),
        ),
        camada_3=Camada3(
            acomodacoes_ativas=["Checklist de três passos na carteira."],
            modificacoes_formais_pei_se_aplicavel=(
                "Não há modificação formal prevista: nada de versão simplificada da atividade."
            ),
        ),
    )
    assert violacoes_de_inclusao(plano, RESTRICOES) == []


@pytest.mark.parametrize(
    "texto,trecho",
    [
        (
            "O profissional de apoio fica ao lado do aluno o tempo todo.",
            "efeito velcro",
        ),
        (
            "Versão simplificada da atividade para quem tem dificuldade.",
            "currículo paralelo",
        ),
        ("Levar o aluno para outra sala na hora da atividade.", "ensino nuclear"),
        ("Formar o grupo dos que têm dificuldade.", "agrupamento homogêneo"),
        ("Adotar um ensina, o outro apoia em todas as aulas.", "coensino"),
        ("Dar mais exercícios iguais para quem termina rápido.", "altas habilidades"),
        ("Sentar o aluno no fundo da sala.", "fundo da sala"),
    ],
)
def test_guardrails_bloqueiam_os_erros_do_documento(texto, trecho):
    plano = _plano(
        camada_2=Camada2(
            agrupamento_flexivel=texto,
            modelo_coensino_ou_papel_apoio="O apoio circula pela sala.",
        )
    )
    erros = violacoes_de_inclusao(plano, RESTRICOES)
    assert any(trecho in e for e in erros), erros


def test_objetivo_com_metodo_fixo_e_recusado():
    plano = _plano(objetivo="Copiar do quadro a resolução de 2x + 4 = 12.")
    erros = violacoes_de_inclusao(plano, RESTRICOES)
    assert any("objetivo não pode fixar um único meio" in e for e in erros)


def test_avaliacao_sem_dois_formatos_e_recusada():
    plano = _plano(
        avaliacao_formativa=AvaliacaoFormativa(
            criterios_sucesso=["Monta a equação."],
            formatos_equivalentes_entrega=["Resolução escrita no caderno."],
        )
    )
    erros = violacoes_de_inclusao(plano, RESTRICOES)
    assert any("formatos equivalentes" in e for e in erros)


def test_plano_que_estoura_o_tempo_e_recusado():
    plano = _plano()
    plano.etapas[-1].minutos = 60
    erros = violacoes_de_inclusao(plano, RESTRICOES)
    assert any("máximo é 50" in e for e in erros)
