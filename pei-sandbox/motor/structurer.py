"""A1 Estruturador: texto livre (já pseudonimizado) → PerfilAluno / PerfilTurma. Cacheado por turma."""

import json
import re

from .config import BNCC
from .llm import LLM, bloco, carregar_prompt
from .privacy import sem_acento
from .schemas import (
    Cuidados,
    PerfilAluno,
    PerfilAlunoLLM,
    PerfilTurma,
    PerfilTurmaLLM,
    Pesos,
    Requisitos,
)

_BNCC = re.compile(r"^(EF\d{2}[A-Z]{2}\d{2}|EM13[A-Z]{3}\d{3})$")


def catalogo_bncc(disciplina: str) -> dict[str, str]:
    """Catálogo local da disciplina (data/bncc/<disciplina>.json); vazio se não houver."""
    arquivo = BNCC / f"{sem_acento(disciplina).lower().strip()}.json"
    return json.loads(arquivo.read_text(encoding="utf-8"))["habilidades"] if arquivo.exists() else {}


async def estruturar_aluno(llm: LLM, agente_id: str, descricao: str) -> PerfilAluno:
    saida = await llm.gerar(
        PerfilAlunoLLM,
        papel=f"estruturador:{agente_id}",
        sistema=carregar_prompt("estruturador_aluno", agente_id=agente_id),
        usuario=bloco("descricao_professor", descricao),
        temperatura=0.1,
        cache=True,
    )
    return PerfilAluno(**saida.model_dump(), agente_id=agente_id, descricao=descricao)


def perfil_minimo(agente_id: str, descricao: str) -> PerfilAluno:
    """Quando o Estruturador falha, o agente ainda roda com a descrição bruta e pesos neutros."""
    return PerfilAluno(
        agente_id=agente_id, descricao=descricao, necessidades=[], forcas=[], lacunas=[], cuidados=Cuidados(),
        requisitos_espaciais=Requisitos(), pesos_espaciais=Pesos(visao=0.5, sens_ruido=0.5),
        diretrizes_comunicacao=[], degradado=True,
    )


async def estruturar_turma(llm: LLM, disciplina: str, assunto: str, descricao: str) -> PerfilTurma:
    catalogo = catalogo_bncc(disciplina)

    def validar(t: PerfilTurmaLLM) -> list[str]:
        if catalogo:
            ruins = [c for c in t.habilidades_bncc if c not in catalogo]
            return [f"códigos fora de <catalogo_bncc>: {ruins}; use só códigos do catálogo ou deixe vazio"] if ruins else []
        ruins = [c for c in t.habilidades_bncc if not _BNCC.match(c)]
        return [f"códigos BNCC fora do formato oficial (ex.: EF07MA18): {ruins}"] if ruins else []

    saida = await llm.gerar(
        PerfilTurmaLLM,
        papel="estruturador:TURMA",
        sistema=carregar_prompt("estruturador_turma"),
        usuario=bloco("disciplina", disciplina) + "\n" + bloco("assunto", assunto) + "\n"
        + bloco("descricao_professor", descricao) + ("\n" + bloco("catalogo_bncc", catalogo) if catalogo else ""),
        temperatura=0.1,
        validar=validar,
        cache=True,
    )
    return PerfilTurma(**saida.model_dump(), componente=disciplina, assunto=assunto, descricao=descricao)


def turma_padrao(disciplina: str, assunto: str, descricao: str) -> PerfilTurma:
    return PerfilTurma(
        serie="não informada", total_alunos=35, duracao_min=50, habilidades_bncc=[], nivel_medio="não informado",
        ritmo="medio", recursos=["quadro"], mediador=False, nivel_ruido_base="medio", observacoes=[],
        suposicoes=["Estruturador da turma falhou: valores típicos de escola pública"],
        componente=disciplina, assunto=assunto, descricao=descricao, degradado=True,
    )
