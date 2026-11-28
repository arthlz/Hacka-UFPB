"""A3 Planejador: disciplina + assunto + turma + restrições → rascunho padrão que os agentes criticam."""

from .llm import LLM, bloco, carregar_prompt
from .schemas import PerfilTurma, Rascunho, Restricoes
from .validacao import violacoes


async def planejar(llm: LLM, turma: PerfilTurma, restricoes: Restricoes) -> Rascunho:
    def validar(r: Rascunho) -> list[str]:
        erros = []
        ids = [e.etapa_id for e in r.etapas]
        esperado = [f"e{i}" for i in range(1, len(ids) + 1)]
        if ids != esperado:
            erros.append(f"etapa_id deve seguir {esperado}, veio {ids}")
        total = sum(e.minutos for e in r.etapas)
        if total != restricoes.duracao_min:
            erros.append(f"a soma dos minutos é {total}; deve ser exatamente {restricoes.duracao_min}")
        fora = sorted({x for e in r.etapas for x in e.recursos} - set(restricoes.recursos))
        if fora:
            erros.append(f"recursos indisponíveis {fora}; disponíveis: {restricoes.recursos}")
        for e in r.etapas:
            erros += [f"etapa {e.etapa_id}: {v}" for v in violacoes(f"{e.titulo} {e.descricao} {e.material}", restricoes)]
        return erros

    sistema = carregar_prompt(
        "planejador", disciplina=turma.componente, assunto=turma.assunto, duracao=restricoes.duracao_min,
        recursos=", ".join(restricoes.recursos),
    )
    perfil = turma.model_dump(mode="json", exclude={"agente_id", "degradado", "descricao"})
    usuario = bloco("perfil_turma", perfil) + "\n" + bloco("restricoes", restricoes)
    return await llm.gerar(
        Rascunho, papel="planejador", sistema=sistema, usuario=usuario, temperatura=0.5, max_tokens=6000,
        validar=validar, cache=True,
    )
