"""Regras de inclusão conferidas por código, tiradas de "Planejamento de Aula Para Neurodivergentes".

O modelo escreve o plano; aqui garantimos o que não pode depender de boa vontade:
- a turma inteira tem opções (Camada 1), e o aluno neurodivergente não fica num currículo paralelo;
- as micro-adaptações só existem para quem o professor descreveu;
- os erros documentados (efeito velcro, currículo empobrecido, deriva do coensino, retirada da
  aula nuclear, agrupamento homogêneo, sobrecarga inviável) são barrados por padrão de texto.
"""

from __future__ import annotations

import re

from .schemas import PlanoAula, Restricoes
from .validacao import sem_acento

# Frases que materializam os erros listados no documento, mesmo quando parecem pedagógicas.
_GUARDRAILS: list[tuple[str, str]] = [
    (
        (
            r"\b(acompanhante|profissional de apoio|mediador)[^.]{0,40}"
            r"(o tempo todo|todo o tempo|ao lado|colado|em tempo integral|durante toda a aula)\b"
        ),
        "efeito velcro: o apoio não pode ficar colado no aluno a aula inteira",
    ),
    (
        r"\b(versao|aula|conteudo|material)\s+(simplificad|reduzid|facilitad)\w*",
        "currículo paralelo empobrecido: simplificar o conteúdo exige modificação formal no PEI",
    ),
    (
        r"\bnao (precisa|necessita) (aprender|acompanhar|fazer)\b",
        "currículo paralelo empobrecido: a expectativa não pode cair por suposição de incapacidade",
    ),
    (
        (
            r"\b(retirar|levar|tirar)\s+(o aluno|a aluna|ele|ela)?[^.]{0,30}"
            r"\b(fora da sala|para outra sala|da aula)\b"
        ),
        "substituição do ensino nuclear: o apoio acontece em tempo adicional, sem sair da aula",
    ),
    (
        (
            r"\bgrupo\s+(dos|das)\s+(que|com)\s+(mais\s+)?"
            r"(tem|apresentam|sao|estao)?\s*"
            r"(dificuldade|dificuldades|nao sabem|defasagem)\b"
        ),
        "agrupamento homogêneo rígido de baixo desempenho",
    ),
    (
        r"\b(um|1)\s+ensina,?\s*(e\s+)?(o\s+outro|1)\s+(apoia|observa)\b",
        "deriva do coensino: 'um ensina, um apoia' não pode ser o padrão de todas as aulas",
    ),
    (
        r"\bmais (exercicios|atividades) (iguais|do mesmo tipo)\b",
        "altas habilidades: quem termina rápido recebe aprofundamento, não repetição",
    ),
    (
        r"\bno (fundo|ultimo lugar) da sala\b",
        "isolar o estudante no fundo da sala",
    ),
]

# "Não usar versão simplificada" e "nunca retirar da aula" são o oposto do erro: não bloqueiam.
_NEGACAO = re.compile(
    r"\b(nao|nunca|jamais|sem|evite|evitar|evitando|proibido|proibida|nenhum|nenhuma|nada|"
    r"em vez de)\b[^.;]{0,40}$"
)

_METODOS_NO_OBJETIVO = re.compile(
    r"\b(copiar|preencher|assistir|ler em voz alta|resolver por escrito|entregar em folha)\b"
)


def _normalizar(texto: str) -> str:
    return re.sub(r"\s+", " ", sem_acento(texto).lower())


def _textos_do_plano(plano: PlanoAula) -> list[tuple[str, str]]:
    """(onde, texto) de tudo que o professor lê no plano final."""
    itens: list[tuple[str, str]] = [
        ("objetivo", plano.objetivo),
        ("pré-avaliação", plano.pre_avaliacao_compactacao),
        ("camada 2 · agrupamento", plano.camada_2.agrupamento_flexivel),
        ("camada 2 · apoio", plano.camada_2.modelo_coensino_ou_papel_apoio),
        (
            "camada 3 · modificações",
            plano.camada_3.modificacoes_formais_pei_se_aplicavel,
        ),
        ("monitoramento", plano.monitoramento.registro_pei_e_familia),
    ]
    for e in plano.etapas:
        itens.append((f"etapa {e.etapa_id}", f"{e.titulo}. {e.descricao}"))
    for campo in (
        "engajamento_opcoes",
        "representacao_opcoes",
        "acao_expressao_opcoes",
    ):
        itens += [
            (f"camada 1 · {campo}", t) for t in getattr(plano.camada_1_dua, campo)
        ]
    for campo in (
        "engajamento",
        "representacao",
        "acao_e_expressao",
        "sensorial_e_comunicacional",
    ):
        itens += [
            (f"barreiras · {campo}", t)
            for t in getattr(plano.barreiras_previstas, campo)
        ]
    itens += [("camada 3 · acomodação", t) for t in plano.camada_3.acomodacoes_ativas]
    itens += [
        ("camada 3 · TA/CAA", t) for t in plano.camada_3.tecnologias_assistivas_e_caa
    ]
    itens += [
        ("avaliação · critério", t) for t in plano.avaliacao_formativa.criterios_sucesso
    ]
    itens += [
        ("avaliação · formato", t)
        for t in plano.avaliacao_formativa.formatos_equivalentes_entrega
    ]
    itens += [
        ("avaliação · acomodação", t)
        for t in plano.avaliacao_formativa.acomodacoes_na_avaliacao
    ]
    itens += [
        ("monitoramento · indicador", t)
        for t in plano.monitoramento.indicadores_reducao_barreiras
    ]
    return itens


def violacoes_de_inclusao(plano: PlanoAula, restricoes: Restricoes) -> list[str]:
    """Erros que voltam ao Juiz como feedback de validação."""
    erros: list[str] = []

    # Objetivo firme, sem método: o mesmo para a turma inteira.
    if _METODOS_NO_OBJETIVO.search(_normalizar(plano.objetivo)):
        erros.append(
            "objetivo não pode fixar um único meio (copiar/preencher/assistir); "
            "descreva o que o estudante aprende, não como entrega"
        )
    if len(plano.objetivo) > 400:
        erros.append("objetivo longo demais: mantenha uma frase de meta curricular")

    # Balança turma × aluno: a Camada 1 é da turma inteira e precisa existir de fato.
    if not plano.camada_1_dua.engajamento_opcoes:
        erros.append("camada 1 sem opções de engajamento para a turma inteira")
    if not plano.camada_1_dua.representacao_opcoes:
        erros.append("camada 1 sem opções de representação para a turma inteira")
    if not plano.camada_1_dua.acao_expressao_opcoes:
        erros.append("camada 1 sem opções de ação e expressão para a turma inteira")
    if len(plano.avaliacao_formativa.formatos_equivalentes_entrega) < 2:
        erros.append(
            "avaliação precisa de pelo menos dois formatos equivalentes de entrega "
            "(ex.: resolução escrita e explicação oral)"
        )

    # A aula nuclear não pode ser substituída por atendimento paralelo.
    if not plano.etapas:
        erros.append("plano sem etapas")
    total = sum(e.minutos for e in plano.etapas)
    if total > restricoes.duracao_min:
        erros.append(f"plano soma {total} min; o máximo é {restricoes.duracao_min}")

    # Guardrails textuais documentados.
    for onde, texto in _textos_do_plano(plano):
        normalizado = _normalizar(texto)
        for padrao, motivo in _GUARDRAILS:
            if _tem_erro(normalizado, padrao):
                erros.append(f"{onde}: {motivo} — reescreva sem essa formulação")
    return erros


def _tem_erro(texto: str, padrao: str) -> bool:
    """Ignora o trecho quando ele aparece negado ("não usar versão simplificada")."""
    for achado in re.finditer(padrao, texto):
        antes = texto[: achado.start()]
        if not _NEGACAO.search(antes):
            return True
    return False


def resumo_para_entrega(plano: PlanoAula) -> dict:
    """Recorte usado no PDF e no retorno da API, sem depender da ordem dos campos."""
    return {
        "objetivo": plano.objetivo,
        "etapas": len(plano.etapas),
        "camada_1": len(plano.camada_1_dua.engajamento_opcoes)
        + len(plano.camada_1_dua.representacao_opcoes)
        + len(plano.camada_1_dua.acao_expressao_opcoes),
        "acomodacoes": len(plano.camada_3.acomodacoes_ativas),
        "indicadores": len(plano.monitoramento.indicadores_reducao_barreiras),
    }
