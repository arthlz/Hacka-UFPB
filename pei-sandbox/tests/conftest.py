import pytest

from motor.schemas import (
    ANCORA,
    Cuidados,
    Estrutura,
    Grade,
    PerfilAluno,
    Pesos,
    Pos,
    Requisitos,
    SalaConfig,
)


def perfil(agente_id: str, visao: float, ruido: float, **requisitos) -> PerfilAluno:
    return PerfilAluno(
        agente_id=agente_id, descricao="—", necessidades=[], forcas=[], lacunas=[], cuidados=Cuidados(),
        requisitos_espaciais=Requisitos(**requisitos), pesos_espaciais=Pesos(visao=visao, sens_ruido=ruido),
        diretrizes_comunicacao=[],
    )


@pytest.fixture
def sala_prototipo() -> SalaConfig:
    """A sala das imagens anexadas: 6x5, janelas do pátio à esquerda, porta do corredor no fundo à direita."""
    return SalaConfig(
        grade=Grade(cols=6, filas=5),
        estruturas=[
            Estrutura(tipo="quadro", parede="frente"),
            Estrutura(tipo="janela", parede="esquerda", ruido="alto", descricao="pátio"),
            Estrutura(tipo="porta", parede="fundo", trecho="fim", ruido="medio", descricao="corredor"),
        ],
        ancora=Pos(col=1, fila=1),
    )


@pytest.fixture
def layout_prototipo() -> dict[str, Pos]:
    return {
        "ALUNO_01": Pos(col=0, fila=3),
        "ALUNO_02": Pos(col=5, fila=4),
        "ALUNO_03": Pos(col=3, fila=4),
        ANCORA: Pos(col=1, fila=1),
    }


@pytest.fixture
def personas() -> list[PerfilAluno]:
    return [perfil("ALUNO_01", 0.6, 1.0), perfil("ALUNO_02", 0.3, 1.0), perfil("ALUNO_03", 1.0, 0.4)]
