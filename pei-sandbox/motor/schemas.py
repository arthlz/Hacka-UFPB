"""Contratos do motor agêntico. Toda saída de modelo passa por eles antes de seguir no pipeline.

Classes com sufixo `LLM` são o que o modelo devolve; o código completa ids e posições
para que o modelo não precise (nem possa) inventá-los.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

TURMA = "TURMA"
ANCORA = "ANCORA"
RASCUNHO = "RASCUNHO"
ORQUESTRADOR = "ORQUESTRADOR"

Nivel = Literal["baixo", "medio", "alto"]
Parede = Literal["frente", "fundo", "esquerda", "direita"]
Trecho = Literal["inicio", "meio", "fim", "inteiro"]
TipoEstrutura = Literal[
    "quadro", "janela", "porta", "ventilador", "ar_condicionado", "mesa_professor", "projetor", "outro"
]
Recurso = Literal[
    "quadro",
    "projetor",
    "computador_professor",
    "internet",
    "copias_impressas",
    "livro_didatico",
    "material_concreto",
    "celulares_alunos",
    "tablets",
    "caixa_som",
]
Faixa = Literal["viavel", "atencao", "critico"]
Confianca = Literal["baixa", "media", "alta"]


class Base(BaseModel):
    model_config = ConfigDict(extra="forbid")


# --- Entrada do professor -------------------------------------------------------------------


class AlunoEntrada(Base):
    nome: str  # fica local; os modelos só recebem o pseudônimo
    descricao: str
    marcador: str | None = None  # rótulo do aluno na imagem da sala, ex.: "A1"


class SalaEntrada(Base):
    imagens: list[str] = []
    descricao: str = ""


class TurmaEntrada(Base):
    descricao_geral: str
    dinamica: str


class EntradaProfessor(Base):
    disciplina: str
    assunto: str
    sala: SalaEntrada
    quantidade_com_especificidade: int = Field(ge=0)
    alunos: list[AlunoEntrada]
    turma: TurmaEntrada

    @model_validator(mode="after")
    def _confere_quantidade(self):
        if self.quantidade_com_especificidade != len(self.alunos):
            raise ValueError(
                f"quantidade_com_especificidade={self.quantidade_com_especificidade}, "
                f"mas {len(self.alunos)} alunos foram descritos"
            )
        return self


# --- Sala -----------------------------------------------------------------------------------


class Pos(Base):
    model_config = ConfigDict(extra="forbid", frozen=True)
    col: int = Field(ge=0)
    fila: int = Field(ge=0)

    def __str__(self):
        return f"({self.col},{self.fila})"


class Grade(Base):
    cols: int = Field(ge=2, le=12)
    filas: int = Field(ge=2, le=12)

    def contem(self, p: Pos) -> bool:
        return p.col < self.cols and p.fila < self.filas


class Estrutura(Base):
    tipo: TipoEstrutura
    parede: Parede
    trecho: Trecho = "inteiro"
    ruido: Nivel | None = None
    descricao: str = ""


class MarcadorLido(Base):
    marcador: str
    posicao: Pos


class LeituraSala(Base):
    """Saída do agente de visão: geometria + onde os alunos marcados sentam hoje."""

    grade: Grade
    estruturas: list[Estrutura]
    celulas_bloqueadas: list[Pos] = []
    ancora: Pos | None = None
    marcadores: list[MarcadorLido] = []
    confianca: Confianca
    observacoes: list[str] = []


class SalaConfig(Base):
    grade: Grade
    estruturas: list[Estrutura]
    celulas_bloqueadas: list[Pos] = []
    ancora: Pos | None = None
    origem_layout: Literal["foto", "texto", "preset", "manual"] = "preset"

    @model_validator(mode="after")
    def _dentro_da_grade(self):
        fora = [p for p in [*self.celulas_bloqueadas, self.ancora] if p and not self.grade.contem(p)]
        if fora:
            raise ValueError(f"posições fora da grade {self.grade.cols}x{self.grade.filas}: {fora}")
        return self


# --- Perfis ---------------------------------------------------------------------------------


class Requisitos(Base):
    cadeira_rodas: bool = False
    sensivel_ruido: bool = False
    baixa_visao: bool = False
    atencao_dispersa: bool = False
    precisa_saida_facil: bool = False
    precisa_ancora: bool = False


class Pesos(Base):
    visao: float = Field(ge=0, le=1)  # quanto ficar longe do quadro prejudica
    sens_ruido: float = Field(ge=0, le=1)  # quanto o ruído prejudica


class Lacuna(Base):
    habilidade: str
    evidencia: str
    severidade: Nivel


class Cuidados(Base):
    pedagogico: list[str] = []
    emocional: list[str] = []
    ambiente: list[str] = []


class PerfilAlunoLLM(Base):
    necessidades: list[str]
    forcas: list[str]
    lacunas: list[Lacuna]
    cuidados: Cuidados
    requisitos_espaciais: Requisitos
    pesos_espaciais: Pesos
    diretrizes_comunicacao: list[str]


class PerfilAluno(PerfilAlunoLLM):
    agente_id: str
    descricao: str  # texto do professor já pseudonimizado
    posicao: Pos | None = None
    degradado: bool = False  # Estruturador falhou e o perfil é mínimo


class PerfilTurmaLLM(Base):
    serie: str
    total_alunos: int = Field(ge=1, le=80)
    duracao_min: int = Field(ge=20, le=200)
    habilidades_bncc: list[str] = Field(max_length=4)
    nivel_medio: str
    ritmo: Nivel
    recursos: list[Recurso]
    mediador: bool
    nivel_ruido_base: Nivel
    observacoes: list[str]
    suposicoes: list[str]


class PerfilTurma(PerfilTurmaLLM):
    agente_id: Literal["TURMA"] = TURMA
    componente: str
    assunto: str
    descricao: str
    degradado: bool = False


class Restricoes(Base):
    total_alunos: int
    alunos_sem_especificidade: int
    duracao_min: int
    recursos: list[Recurso]
    mediador: bool
    nivel_ruido_base: Nivel
    teto_minutos_professor: int


class VetorPercepcao(Base):
    agente_id: str
    posicao: Pos
    dist_quadro: float
    exposicao_ruido: float
    dist_porta: float
    acessivel: bool
    ancora_adjacente: bool
    atrito: int
    faixa: Faixa
    fatores: list[str]


# --- Aula: rascunho e pareceres ---------------------------------------------------------------


class EtapaRascunho(Base):
    etapa_id: str
    titulo: str
    minutos: int = Field(ge=1)
    descricao: str
    material: str
    recursos: list[Recurso]


class Rascunho(Base):
    objetivo: str
    habilidades_bncc: list[str]
    etapas: list[EtapaRascunho] = Field(min_length=3, max_length=7)


class PontoAtrito(Base):
    etapa_id: str
    trecho_exato: str
    motivo: str
    severidade: Nivel


class PontoPositivo(Base):
    etapa_id: str
    motivo: str


class Alerta(Base):
    icone: Literal["enunciado", "ruido", "visao", "ritmo", "tempo", "social", "outro"]
    texto: str = Field(max_length=40)


class ParecerAlunoLLM(Base):
    lacuna_mobilizada: str
    pontos_de_atrito: list[PontoAtrito]
    barreiras_espaciais: list[str]
    alertas: list[Alerta] = Field(max_length=2)
    fala_espacial: str = Field(max_length=200)
    pontos_positivos: list[PontoPositivo]
    pedido: str


class ParecerAluno(ParecerAlunoLLM):
    tipo: Literal["aluno"] = "aluno"
    agente_id: str


class CoberturaBNCC(Base):
    habilidade: str
    coberta: bool
    etapa_ids: list[str]


class ParecerTurmaLLM(Base):
    pontos_de_atrito: list[PontoAtrito]
    riscos_de_ritmo: list[str]
    minutos_estimados: int = Field(ge=1)
    cobertura_bncc: list[CoberturaBNCC]
    pontos_positivos: list[PontoPositivo]
    pedido: str


class ParecerTurma(ParecerTurmaLLM):
    tipo: Literal["turma"] = "turma"
    agente_id: Literal["TURMA"] = TURMA


Parecer = Annotated[ParecerAluno | ParecerTurma, Field(discriminator="tipo")]


class Reacao(Base):
    para: str
    posicao: Literal["apoia", "complementa", "conflita"]
    motivo: str
    proposta: str = ""


class ReplicaLLM(Base):
    reacoes: list[Reacao]
    pedido_revisado: str


class Replica(ReplicaLLM):
    agente_id: str


# --- Orquestrador-Juiz ----------------------------------------------------------------------


class EtapaPlano(Base):
    etapa_id: str
    titulo: str
    minutos: int = Field(ge=1)
    descricao: str
    recursos: list[Recurso]


class PlanoAula(Base):
    objetivo: str
    habilidades_bncc: list[str]
    etapas: list[EtapaPlano] = Field(min_length=3, max_length=8)


class AjusteDUA(Base):
    descricao: str
    etapa_ids: list[str] = Field(min_length=1)
    beneficiados: list[str] = Field(min_length=1)


class ItemAdaptacao(Base):
    etapa_id: str
    acao: str
    minutos_professor: int = Field(ge=0, le=15)
    lacunas: list[str] = []  # ids das lacunas do perfil tratadas pelo item (ex.: "L1")


class MicroAdaptacao(Base):
    agente_id: str
    itens: list[ItemAdaptacao] = Field(min_length=1)
    justificativa: str


class ConflitoResolvido(Base):
    agentes: list[str] = Field(min_length=2, max_length=2)
    tema: str
    decisao: str
    motivo: str


class Veto(Base):
    origem: str
    sugestao: str
    restricao_violada: str
    motivo: str
    alternativa: str


class MovimentoLLM(Base):
    id: str  # agente_id do aluno ou "ANCORA"
    para: Pos
    motivo: str
    fala_apos: str = Field(default="", max_length=200)


class SaidaJuiz(Base):
    plano: PlanoAula
    ajustes_dua: list[AjusteDUA]
    micro_adaptacoes: list[MicroAdaptacao]
    conflitos_resolvidos: list[ConflitoResolvido]
    vetos: list[Veto]
    remanejamento: list[MovimentoLLM]
    metas_atividade: list[str] = Field(min_length=1, max_length=3)


class Movimento(Base):
    id: str
    de: Pos | None
    para: Pos
    motivo: str
    fala_apos: str = ""
    origem: Literal["juiz", "otimizador"] = "juiz"


class MovimentoDescartado(Base):
    movimento: MovimentoLLM
    erro: str


class Remanejamento(Base):
    aceitos: list[Movimento]
    descartados: list[MovimentoDescartado]
    usou_otimizador: bool = False
    motivo_otimizador: str = ""
    layout_antes: dict[str, Pos]
    layout_depois: dict[str, Pos]
    vetores_antes: list[VetorPercepcao]
    vetores_depois: list[VetorPercepcao]
    atrito_medio_antes: float
    atrito_medio_depois: float
    criticos_antes: int
    criticos_depois: int


# --- Verificação por persona (harness de teste, não vai para os agentes) ----------------------


class CriterioAuditadoLLM(Base):
    indice: int = Field(ge=0)
    atendido: bool
    evidencia: str
    comentario: str


class AuditoriaLLM(Base):
    criterios: list[CriterioAuditadoLLM]


class CheckCodigo(Base):
    criterio: str
    ok: bool
    valor: str


class CriterioAuditado(Base):
    criterio: str
    atendido: bool
    evidencia: str
    comentario: str


class VerificacaoPersona(Base):
    agente_id: str
    codigo: list[CheckCodigo] = []  # conferido por código: espaço e regras rígidas
    pedagogico: list[CriterioAuditado] = []
    erro: str | None = None


# --- Execução -------------------------------------------------------------------------------


class Mensagem(Base):
    seq: int
    rodada: int  # 0 preparação, 1 pareceres, 2 réplica, 3 síntese
    de: str
    para: str
    tipo: Literal["briefing", "perfil", "sala", "rascunho", "parecer", "mural", "reacao", "replica",
                  "dossie", "sintese", "micro_adaptacao", "veto", "remanejamento", "falha", "aviso"]
    resumo: str
    t_ms: float


class Chamada(Base):
    papel: str
    modelo: str
    inicio_ms: float
    fim_ms: float
    tokens_entrada: int = 0
    tokens_saida: int = 0
    tokens_raciocinio: int = 0
    custo_usd: float = 0
    tentativas: int = 1
    fallback: bool = False
    cache: bool = False
    erro: str | None = None

    @property
    def latencia_ms(self) -> float:
        return self.fim_ms - self.inicio_ms


class Run(Base):
    run_id: str
    criado_em: str
    modelos: dict[str, str]
    disciplina: str
    assunto: str
    leitura_sala: LeituraSala | None
    sala: SalaConfig
    turma: PerfilTurma
    alunos: list[PerfilAluno]
    restricoes: Restricoes
    rascunho: Rascunho | None = None
    pareceres: list[Parecer] = []
    replicas: list[Replica] = []
    nao_avaliados: list[str] = []
    degradado: bool = False
    juiz: SaidaJuiz | None = None
    remanejamento: Remanejamento | None = None
    verificacao: list[VerificacaoPersona] = []
    avisos: list[str] = []
    erro: str | None = None
    mensagens: list[Mensagem] = []
    chamadas: list[Chamada] = []
    etapas_ms: dict[str, float] = {}
