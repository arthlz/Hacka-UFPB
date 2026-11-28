"""Contratos Pydantic do motor de orquestração multiagente (DeepSeek em todos os contextos)."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

TURMA = "TURMA"
ANCORA = "ANCORA"
RASCUNHO = "RASCUNHO"
ORQUESTRADOR = "ORQUESTRADOR"

Nivel = Literal["baixo", "medio", "alto"]
Confianca = Literal["baixa", "media", "alta"]
Parede = Literal["frente", "fundo", "esquerda", "direita"]
Trecho = Literal["inicio", "meio", "fim", "inteiro"]
TipoEstrutura = Literal[
    "quadro",
    "janela",
    "porta",
    "ventilador",
    "ar_condicionado",
    "mesa_professor",
    "projetor",
    "outro",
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
StatusAula = Literal[
    "CRIADA",
    "PLANEJANDO_RASCUNHO",
    "RODADA_1_PARECERES",
    "RODADA_2_MURAL",
    "ORQUESTRADOR_JUIZ",
    "GERANDO_SLIDES_BASE",
    "CONCLUIDA",
    "FALHOU",
]


class Base(BaseModel):
    model_config = ConfigDict(extra="forbid")


# --- Sala e análise visual -------------------------------------------------------------------


class Pos(Base):
    model_config = ConfigDict(extra="forbid", frozen=True)
    col: int = Field(ge=0)
    fila: int = Field(ge=0)

    def __str__(self) -> str:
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


class AnaliseVisualSalaLLM(Base):
    """Rascunho devolvido pelo DeepSeek ao analisar imagens do ambiente da sala."""

    total_cadeiras: int = Field(ge=1, le=144)
    grade_sugerida: Grade
    celulas_sem_carteira: list[Pos] = []
    estruturas: list[Estrutura]
    recursos_detectados: list[Recurso] = []
    carteiras_moveis: bool = True
    ancora_sugerida: Pos | None = None
    marcadores: list[MarcadorLido] = []
    confianca: Confianca
    itens_observados: list[str] = []


class AnaliseVisualSala(AnaliseVisualSalaLLM):
    """Proposta visual já reconciliada (grade × cadeiras) pronta para confirmação humana."""

    aviso_confirmacao: str = "Revise e confirme principalmente a quantidade de cadeiras, as fileiras e os recursos disponíveis."


class SalaConfirmada(Base):
    """Geometria e contagem de cadeiras confirmadas pelo professor."""

    total_cadeiras: int = Field(ge=1, le=144)
    grade: Grade
    estruturas: list[Estrutura]
    celulas_bloqueadas: list[Pos] = []
    carteiras_moveis: bool = True
    ancora: Pos | None = None
    origem_layout: Literal["foto_confirmada", "manual", "preset"] = "manual"

    @model_validator(mode="after")
    def _validar_geometria(self):
        fora = [
            p
            for p in [*self.celulas_bloqueadas, self.ancora]
            if p and not self.grade.contem(p)
        ]
        if fora:
            raise ValueError(
                f"posições fora da grade {self.grade.cols}x{self.grade.filas}: {fora}"
            )
        if self.ancora and self.ancora in set(self.celulas_bloqueadas):
            raise ValueError(
                f"o colega-âncora em {self.ancora} está numa posição sem carteira"
            )
        return self


class MapaEspacialSala(Base):
    dist_quadro: list[list[float]]
    exposicao_ruido: list[list[float]]
    acessivel: list[list[bool]]
    cadeiras_disponiveis: int
    formula_atrito: str


# --- Perfis e formulário da turma ------------------------------------------------------------


class Requisitos(Base):
    cadeira_rodas: bool = False
    sensivel_ruido: bool = False
    baixa_visao: bool = False
    atencao_dispersa: bool = False
    precisa_saida_facil: bool = False
    precisa_ancora: bool = False


class Pesos(Base):
    visao: float = Field(ge=0, le=1)
    sens_ruido: float = Field(ge=0, le=1)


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
    descricao: str
    posicao: Pos | None = None
    degradado: bool = False


class SinteseTurmaLLM(Base):
    """Síntese estruturada a partir do relato livre da turma e da dinâmica (não sobrescreve campos fixos)."""

    nivel_medio: str
    ritmo: Nivel
    observacoes: list[str]


class PerfilTurma(Base):
    agente_id: Literal["TURMA"] = TURMA
    serie: str
    total_alunos: int = Field(ge=1, le=80)
    duracao_min: int = Field(ge=20, le=200)
    mediador: bool
    recursos: list[Recurso]
    nivel_ruido_base: Nivel
    nivel_medio: str
    ritmo: Nivel
    observacoes: list[str]
    descricao_turma: str
    dinamica_sala: str
    degradado: bool = False


class AlunoFormularioInput(Base):
    alias: str | None = None
    descricao: str = Field(min_length=10, max_length=6000)
    posicao: Pos | None = None


class TurmaFormularioInput(Base):
    nome: str = Field(min_length=2, max_length=120)
    serie: str = Field(min_length=2, max_length=80)
    total_alunos: int = Field(ge=1, le=80)
    duracao_min: int = Field(ge=20, le=200)
    mediador: bool = False
    recursos: list[Recurso] = Field(min_length=1)
    nivel_ruido_base: Nivel = "medio"
    descricao_turma: str = Field(min_length=10, max_length=6000)
    dinamica_sala: str = Field(min_length=10, max_length=6000)
    sala: SalaConfirmada
    quantidade_com_especificidade: int = Field(ge=0, le=12)
    alunos: list[AlunoFormularioInput] = []

    @model_validator(mode="after")
    def _conferir_alunos_e_sala(self):
        if self.quantidade_com_especificidade != len(self.alunos):
            raise ValueError(
                f"quantidade_com_especificidade={self.quantidade_com_especificidade}, "
                f"mas {len(self.alunos)} alunos foram informados."
            )
        if self.quantidade_com_especificidade > self.total_alunos:
            raise ValueError(
                "A quantidade de alunos com especificidade passa do total da turma."
            )
        bloqueadas = set(self.sala.celulas_bloqueadas)
        ocupadas: dict[Pos, str] = {}
        if self.sala.ancora:
            ocupadas[self.sala.ancora] = ANCORA
        for i, a in enumerate(self.alunos, 1):
            if a.posicao is None:
                continue
            if not self.sala.grade.contem(a.posicao):
                raise ValueError(
                    f"Aluno {i}: posição {a.posicao} fora da grade da sala."
                )
            if a.posicao in bloqueadas:
                raise ValueError(
                    f"Aluno {i}: posição {a.posicao} não tem carteira disponível."
                )
            if a.posicao in ocupadas:
                raise ValueError(
                    f"Aluno {i}: carteira {a.posicao} já está ocupada por {ocupadas[a.posicao]}."
                )
            ocupadas[a.posicao] = f"ALUNO_{i:02d}"
        return self


class AtualizarSalaInput(Base):
    sala: SalaConfirmada
    posicoes_alunos: dict[str, Pos | None] = {}
    recursos: list[Recurso] | None = None
    nivel_ruido_base: Nivel | None = None
    total_alunos: int | None = Field(default=None, ge=1, le=80)
    duracao_min: int | None = Field(default=None, ge=20, le=200)
    mediador: bool | None = None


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


class Restricoes(Base):
    total_alunos: int
    alunos_sem_especificidade: int
    duracao_min: int
    recursos: list[Recurso]
    mediador: bool
    nivel_ruido_base: Nivel
    teto_minutos_professor: int
    total_cadeiras: int


class TurmaOrquestrada(Base):
    id: str
    nome: str
    criado_em: str
    atualizado_em: str
    turma: PerfilTurma
    sala: SalaConfirmada
    mapa_espacial: MapaEspacialSala
    alunos: list[PerfilAluno]
    vetores_atuais: list[VetorPercepcao]
    atrito_medio_atual: float
    criticos_atuais: int
    entidades_removidas_total: int = 0
    avisos: list[str] = []


# --- Conteúdo base (capítulo do livro) e aula ------------------------------------------------


class PaginaConteudoBase(Base):
    indice: int
    texto_limpo: str


class ConteudoBaseExtraido(Base):
    titulo_sugerido: str
    total_paginas: int
    caracteres: int
    texto_limpo: str
    paginas: list[PaginaConteudoBase]
    entidades_removidas: int = 0


class NovaAulaInput(Base):
    disciplina: str = Field(min_length=2, max_length=120)
    assunto: str = Field(min_length=2, max_length=240)
    conteudo_base: str = Field(default="", max_length=60000)
    titulo_conteudo_base: str = Field(default="", max_length=200)
    roteiro_basico: str = Field(default="", max_length=8000)
    rodadas: Literal[1, 2] = 2
    habilidades_escolhidas: list[str] = Field(default_factory=list, max_length=3)


class RevisaoInput(Base):
    """Pedido de ajuste do professor sobre um plano já entregue."""

    ajustes: str = Field(min_length=3, max_length=4000)
    rodadas: Literal[1, 2] = 2


class HabilidadesAulaLLM(Base):
    habilidades_bncc: list[str] = Field(max_length=3)
    suposicoes: list[str] = []


class EtapaRascunho(Base):
    etapa_id: str
    titulo: str
    minutos: int = Field(ge=1)
    descricao: str
    material: str
    recursos: list[Recurso]


class BarreirasPrevistas(Base):
    engajamento: list[str] = Field(default_factory=list, max_length=5)
    representacao: list[str] = Field(default_factory=list, max_length=5)
    acao_e_expressao: list[str] = Field(default_factory=list, max_length=5)
    sensorial_e_comunicacional: list[str] = Field(default_factory=list, max_length=5)


class Camada1DUA(Base):
    """Opções abertas à turma inteira, sem rótulo de diagnóstico (DUA 3.0)."""

    engajamento_opcoes: list[str] = Field(min_length=1, max_length=4)
    representacao_opcoes: list[str] = Field(min_length=1, max_length=4)
    acao_expressao_opcoes: list[str] = Field(min_length=1, max_length=4)


class Camada2(Base):
    agrupamento_flexivel: str = Field(min_length=3, max_length=400)
    modelo_coensino_ou_papel_apoio: str = Field(min_length=3, max_length=400)


class Camada3(Base):
    acomodacoes_ativas: list[str] = Field(default_factory=list, max_length=8)
    tecnologias_assistivas_e_caa: list[str] = Field(default_factory=list, max_length=6)
    modificacoes_formais_pei_se_aplicavel: str = ""


class ChecklistAcessibilidade(Base):
    linguagem_simples: bool = True
    espacamento_tipografico_amplo: bool = True
    wcag_contraste_alt_legendas: bool = True


class AvaliacaoFormativa(Base):
    criterios_sucesso: list[str] = Field(min_length=1, max_length=5)
    formatos_equivalentes_entrega: list[str] = Field(min_length=1, max_length=4)
    acomodacoes_na_avaliacao: list[str] = Field(default_factory=list, max_length=5)


class Monitoramento(Base):
    indicadores_reducao_barreiras: list[str] = Field(min_length=2, max_length=4)
    registro_pei_e_familia: str = Field(min_length=3, max_length=600)


class Rascunho(Base):
    objetivo: str
    habilidades_bncc: list[str]
    etapas: list[EtapaRascunho] = Field(min_length=3, max_length=7)
    opcoes_dua: Camada1DUA | None = None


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


# --- Orquestrador-Juiz e remanejamento -------------------------------------------------------


class EtapaPlano(Base):
    etapa_id: str
    titulo: str
    minutos: int = Field(ge=1)
    descricao: str
    recursos: list[Recurso]


class PlanoAula(Base):
    """Plano inclusivo final, na estrutura de "Planejamento de Aula Para Neurodivergentes"."""

    objetivo: str
    habilidades_bncc: list[str]
    etapas: list[EtapaPlano] = Field(min_length=3, max_length=8)
    pre_avaliacao_compactacao: str = ""
    barreiras_previstas: BarreirasPrevistas = Field(default_factory=BarreirasPrevistas)
    camada_1_dua: Camada1DUA
    camada_2: Camada2
    camada_3: Camada3 = Field(default_factory=Camada3)
    checklist_acessibilidade: ChecklistAcessibilidade = Field(
        default_factory=ChecklistAcessibilidade
    )
    avaliacao_formativa: AvaliacaoFormativa
    monitoramento: Monitoramento


class AjusteDUA(Base):
    descricao: str
    etapa_ids: list[str] = Field(min_length=1)
    beneficiados: list[str] = Field(min_length=1)


class ItemAdaptacao(Base):
    etapa_id: str
    acao: str
    minutos_professor: int = Field(ge=0, le=15)
    lacunas: list[str] = []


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
    id: str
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


# --- Documento base para futura geração de slides --------------------------------------------


class LaminaSlide(Base):
    numero: int = Field(ge=1)
    etapa_id: str
    titulo: str
    tempo_min: int = Field(ge=1)
    layout_sugerido: Literal[
        "abertura_agenda",
        "conceito_esquema",
        "exemplo_passo_a_passo",
        "pratica_guiada",
        "fechamento_checagem",
    ]
    topicos_slide: list[str] = Field(min_length=1, max_length=5)
    elemento_visual: str
    exemplo_ou_exercicio: str = ""
    modo_quadro_sem_projetor: str
    notas_fala_professor: str


class DocumentoBaseSlidesLLM(Base):
    titulo_deck: str
    objetivo_apresentacao: str
    fonte_conteudo_base: str
    diretrizes_visuais_dua: list[str] = Field(min_length=2, max_length=6)
    laminas: list[LaminaSlide] = Field(min_length=4, max_length=12)


class DocumentoBaseSlides(DocumentoBaseSlidesLLM):
    disciplina: str
    assunto: str
    serie: str


# --- Rastreamento de mensagens, telemetria e aula persistida ---------------------------------


class MensagemOrquestracao(Base):
    seq: int
    rodada: int
    de: str
    para: str
    tipo: Literal[
        "briefing",
        "rascunho",
        "parecer",
        "mural",
        "reacao",
        "replica",
        "dossie",
        "sintese",
        "micro_adaptacao",
        "veto",
        "remanejamento",
        "slides",
        "falha",
        "aviso",
    ]
    resumo: str
    t_ms: float


class ChamadaLLM(Base):
    papel: str
    modelo: str
    inicio_ms: float
    fim_ms: float
    tokens_entrada: int = 0
    tokens_saida: int = 0
    tokens_raciocinio: int = 0
    custo_usd: float = 0.0
    tentativas: int = 1
    fallback: bool = False
    erro: str | None = None


class EventoAulaSSE(Base):
    event_id: str
    aula_id: str
    tipo: Literal[
        "STATUS",
        "MENSAGEM",
        "RASCUNHO_PRONTO",
        "AGENTE_PARECER",
        "MURAL_PUBLICADO",
        "AGENTE_REPLICA",
        "JUIZ_PRONTO",
        "SLIDES_PRONTOS",
        "CONCLUIDA",
        "FALHOU",
    ]
    status: StatusAula
    progresso_pct: int = Field(ge=0, le=100)
    resumo: str
    agente: str | None = None
    emitido_em: str


class HabilidadeAula(Base):
    codigo: str
    unidade: str = ""
    objeto: str = ""
    para_o_professor: str = ""


class AulaOrquestrada(Base):
    id: str
    turma_id: str
    status: StatusAula
    progresso_pct: int = 0
    criado_em: str
    finalizado_em: str | None = None
    disciplina: str
    assunto: str
    titulo_conteudo_base: str = ""
    roteiro_basico: str = ""
    aula_base_id: str | None = None
    ajustes_professor: str = ""
    validada_em: str | None = None
    possui_conteudo_base: bool = False
    conteudo_base_resumo: str = ""
    conteudo_base_texto: str = ""
    habilidades_bncc: list[str] = []
    habilidades_detalhe: list[HabilidadeAula] = []
    habilidades_escolhidas: list[str] = []
    suposicoes_bncc: list[str] = []
    rodadas: int = 2
    modelos: dict[str, str] = {}
    restricoes: Restricoes
    rascunho: Rascunho | None = None
    pareceres: list[Parecer] = []
    mural: dict[str, dict] = {}
    replicas: list[Replica] = []
    nao_avaliados: list[str] = []
    degradado: bool = False
    juiz: SaidaJuiz | None = None
    remanejamento: Remanejamento | None = None
    documento_slides: DocumentoBaseSlides | None = None
    mensagens: list[MensagemOrquestracao] = []
    chamadas: list[ChamadaLLM] = []
    etapas_ms: dict[str, float] = {}
    custo_total_usd: float = 0.0
    custo_total_brl: float = 0.0
    avisos: list[str] = []
    erro: str | None = None


class SugestaoHabilidade(Base):
    codigo: str
    ano: int
    unidade: str
    objeto: str
    descricao: str
    para_o_professor: str
    motivo: str
    aderencia: int = Field(ge=0, le=100)


class SugestoesBNCC(Base):
    disciplina: str
    serie: str
    unidade_tematica: str = ""
    sugestoes: list[SugestaoHabilidade] = []
    aviso: str = ""
