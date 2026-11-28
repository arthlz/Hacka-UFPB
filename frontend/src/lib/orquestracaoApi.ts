"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import { API_BASE, ApiRequestError, type ListResponse } from "./api";
import type { LessonDocument } from "../types/domain";

export type Nivel = "baixo" | "medio" | "alto";
export type Confianca = "baixa" | "media" | "alta";
export type Parede = "frente" | "fundo" | "esquerda" | "direita";
export type Trecho = "inicio" | "meio" | "fim" | "inteiro";
export type TipoEstrutura =
  | "quadro"
  | "janela"
  | "porta"
  | "ventilador"
  | "ar_condicionado"
  | "mesa_professor"
  | "projetor"
  | "outro";
export type RecursoOrq =
  | "quadro"
  | "projetor"
  | "computador_professor"
  | "internet"
  | "copias_impressas"
  | "livro_didatico"
  | "material_concreto"
  | "celulares_alunos"
  | "tablets"
  | "caixa_som";
export type FaixaAtrito = "viavel" | "atencao" | "critico";
export type StatusAulaOrq =
  | "CRIADA"
  | "PLANEJANDO_RASCUNHO"
  | "RODADA_1_PARECERES"
  | "RODADA_2_MURAL"
  | "ORQUESTRADOR_JUIZ"
  | "GERANDO_SLIDES_BASE"
  | "CONCLUIDA"
  | "FALHOU";

export const RECURSO_ORQ_ROTULOS: Record<RecursoOrq, string> = {
  quadro: "Quadro branco e pincéis",
  livro_didatico: "Livro didático por aluno",
  copias_impressas: "Cópias / folhas impressas",
  projetor: "Projetor / datashow",
  computador_professor: "Computador do professor",
  internet: "Internet funcionando na sala",
  material_concreto: "Material concreto / manipulável",
  caixa_som: "Caixa de som",
  tablets: "Tablets escolares",
  celulares_alunos: "Celulares liberados para uso",
};

export const PAREDE_ROTULOS: Record<Parede, string> = {
  frente: "Parede da frente",
  fundo: "Parede do fundo",
  esquerda: "Parede esquerda",
  direita: "Parede direita",
};

export const TRECHO_ROTULOS: Record<Trecho, string> = {
  inteiro: "Parede inteira",
  inicio: "Início",
  meio: "Meio",
  fim: "Fim",
};

export const ESTRUTURA_ROTULOS: Record<TipoEstrutura, string> = {
  quadro: "Quadro",
  janela: "Janela",
  porta: "Porta",
  ventilador: "Ventilador",
  ar_condicionado: "Ar-condicionado",
  mesa_professor: "Mesa do professor",
  projetor: "Projetor",
  outro: "Outro item",
};

export const NIVEL_ROTULOS: Record<Nivel, string> = {
  baixo: "Baixo",
  medio: "Médio",
  alto: "Alto",
};

export const FAIXA_ROTULOS: Record<FaixaAtrito, string> = {
  viavel: "Viável (0–30)",
  atencao: "Atenção (31–60)",
  critico: "Barreira crítica (>60)",
};

export const LAYOUT_SLIDE_ROTULOS: Record<string, string> = {
  abertura_agenda: "Abertura e agenda visual",
  conceito_esquema: "Conceito com esquema central",
  exemplo_passo_a_passo: "Exemplo resolvido em passos 1-2-3",
  pratica_guiada: "Prática guiada em blocos",
  fechamento_checagem: "Fechamento e verificação",
};

export interface Pos {
  col: number;
  fila: number;
}

export interface Grade {
  cols: number;
  filas: number;
}

export interface Estrutura {
  tipo: TipoEstrutura;
  parede: Parede;
  trecho: Trecho;
  ruido?: Nivel | null;
  descricao?: string;
}

export interface AnaliseVisualSala {
  total_cadeiras: number;
  grade_sugerida: Grade;
  celulas_sem_carteira: Pos[];
  estruturas: Estrutura[];
  recursos_detectados: RecursoOrq[];
  carteiras_moveis: boolean;
  ancora_sugerida: Pos | null;
  marcadores: Array<{ marcador: string; posicao: Pos }>;
  confianca: Confianca;
  itens_observados: string[];
  aviso_confirmacao: string;
}

export interface SalaConfirmada {
  total_cadeiras: number;
  grade: Grade;
  estruturas: Estrutura[];
  celulas_bloqueadas: Pos[];
  carteiras_moveis: boolean;
  ancora: Pos | null;
  origem_layout: "foto_confirmada" | "manual" | "preset";
}

export interface MapaEspacialSala {
  dist_quadro: number[][];
  exposicao_ruido: number[][];
  acessivel: boolean[][];
  cadeiras_disponiveis: number;
  formula_atrito: string;
}

export interface Pesos {
  visao: number;
  sens_ruido: number;
}

export interface Lacuna {
  habilidade: string;
  evidencia: string;
  severidade: Nivel;
}

export interface PerfilAluno {
  agente_id: string;
  descricao: string;
  posicao: Pos | null;
  necessidades: string[];
  forcas: string[];
  lacunas: Lacuna[];
  cuidados: {
    pedagogico: string[];
    emocional: string[];
    ambiente: string[];
  };
  requisitos_espaciais: {
    cadeira_rodas: boolean;
    sensivel_ruido: boolean;
    baixa_visao: boolean;
    atencao_dispersa: boolean;
    precisa_saida_facil: boolean;
    precisa_ancora: boolean;
  };
  pesos_espaciais: Pesos;
  diretrizes_comunicacao: string[];
  degradado: boolean;
}

export interface PerfilTurma {
  agente_id: "TURMA";
  serie: string;
  total_alunos: number;
  duracao_min: number;
  mediador: boolean;
  recursos: RecursoOrq[];
  nivel_ruido_base: Nivel;
  nivel_medio: string;
  ritmo: Nivel;
  observacoes: string[];
  descricao_turma: string;
  dinamica_sala: string;
  degradado: boolean;
}

export interface VetorPercepcao {
  agente_id: string;
  posicao: Pos;
  dist_quadro: number;
  exposicao_ruido: number;
  dist_porta: number;
  acessivel: boolean;
  ancora_adjacente: boolean;
  atrito: number;
  faixa: FaixaAtrito;
  fatores: string[];
}

export interface TurmaOrquestrada {
  id: string;
  nome: string;
  criado_em: string;
  atualizado_em: string;
  turma: PerfilTurma;
  sala: SalaConfirmada;
  mapa_espacial: MapaEspacialSala;
  alunos: PerfilAluno[];
  vetores_atuais: VetorPercepcao[];
  atrito_medio_atual: number;
  criticos_atuais: number;
  entidades_removidas_total: number;
  avisos: string[];
}

export interface TurmaFormularioPayload {
  nome: string;
  serie: string;
  total_alunos: number;
  duracao_min: number;
  mediador: boolean;
  recursos: RecursoOrq[];
  nivel_ruido_base: Nivel;
  descricao_turma: string;
  dinamica_sala: string;
  sala: SalaConfirmada;
  quantidade_com_especificidade: number;
  alunos: Array<{ descricao: string; posicao: Pos | null }>;
}

export interface ConteudoBaseExtraido {
  titulo_sugerido: string;
  total_paginas: number;
  caracteres: number;
  texto_limpo: string;
  paginas: Array<{ indice: number; texto_limpo: string }>;
  entidades_removidas: number;
}

export interface EtapaRascunho {
  etapa_id: string;
  titulo: string;
  minutos: number;
  descricao: string;
  material: string;
  recursos: RecursoOrq[];
}

export interface Rascunho {
  objetivo: string;
  habilidades_bncc: string[];
  etapas: EtapaRascunho[];
}

export interface PontoAtrito {
  etapa_id: string;
  trecho_exato: string;
  motivo: string;
  severidade: Nivel;
}

export interface ParecerAluno {
  tipo: "aluno";
  agente_id: string;
  lacuna_mobilizada: string;
  pontos_de_atrito: PontoAtrito[];
  barreiras_espaciais: string[];
  alertas: Array<{ icone: string; texto: string }>;
  fala_espacial: string;
  pontos_positivos: Array<{ etapa_id: string; motivo: string }>;
  pedido: string;
}

export interface ParecerTurma {
  tipo: "turma";
  agente_id: "TURMA";
  pontos_de_atrito: PontoAtrito[];
  riscos_de_ritmo: string[];
  minutos_estimados: number;
  cobertura_bncc: Array<{ habilidade: string; coberta: boolean; etapa_ids: string[] }>;
  pontos_positivos: Array<{ etapa_id: string; motivo: string }>;
  pedido: string;
}

export type Parecer = ParecerAluno | ParecerTurma;

export interface Replica {
  agente_id: string;
  reacoes: Array<{
    para: string;
    posicao: "apoia" | "complementa" | "conflita";
    motivo: string;
    proposta: string;
  }>;
  pedido_revisado: string;
}

export interface SaidaJuiz {
  plano: {
    objetivo: string;
    habilidades_bncc: string[];
    etapas: Array<{
      etapa_id: string;
      titulo: string;
      minutos: number;
      descricao: string;
      recursos: RecursoOrq[];
    }>;
  };
  ajustes_dua: Array<{
    descricao: string;
    etapa_ids: string[];
    beneficiados: string[];
  }>;
  micro_adaptacoes: Array<{
    agente_id: string;
    itens: Array<{
      etapa_id: string;
      acao: string;
      minutos_professor: number;
      lacunas: string[];
    }>;
    justificativa: string;
  }>;
  conflitos_resolvidos: Array<{
    agentes: [string, string];
    tema: string;
    decisao: string;
    motivo: string;
  }>;
  vetos: Array<{
    origem: string;
    sugestao: string;
    restricao_violada: string;
    motivo: string;
    alternativa: string;
  }>;
  remanejamento: Array<{
    id: string;
    para: Pos;
    motivo: string;
    fala_apos: string;
  }>;
  metas_atividade: string[];
}

export interface Remanejamento {
  aceitos: Array<{
    id: string;
    de: Pos | null;
    para: Pos;
    motivo: string;
    fala_apos: string;
    origem: "juiz" | "otimizador";
  }>;
  descartados: Array<{
    movimento: { id: string; para: Pos; motivo: string };
    erro: string;
  }>;
  usou_otimizador: boolean;
  motivo_otimizador: string;
  layout_antes: Record<string, Pos>;
  layout_depois: Record<string, Pos>;
  vetores_antes: VetorPercepcao[];
  vetores_depois: VetorPercepcao[];
  atrito_medio_antes: number;
  atrito_medio_depois: number;
  criticos_antes: number;
  criticos_depois: number;
}

export interface LaminaSlide {
  numero: number;
  etapa_id: string;
  titulo: string;
  tempo_min: number;
  layout_sugerido: string;
  topicos_slide: string[];
  elemento_visual: string;
  exemplo_ou_exercicio: string;
  modo_quadro_sem_projetor: string;
  notas_fala_professor: string;
}

export interface DocumentoBaseSlides {
  titulo_deck: string;
  disciplina: string;
  assunto: string;
  serie: string;
  objetivo_apresentacao: string;
  fonte_conteudo_base: string;
  diretrizes_visuais_dua: string[];
  laminas: LaminaSlide[];
}

export interface MensagemOrquestracao {
  seq: number;
  rodada: number;
  de: string;
  para: string;
  tipo: string;
  resumo: string;
  t_ms: number;
}

export interface ChamadaLLM {
  papel: string;
  modelo: string;
  inicio_ms: number;
  fim_ms: number;
  tokens_entrada: number;
  tokens_saida: number;
  tokens_raciocinio: number;
  custo_usd: number;
  tentativas: number;
  fallback: boolean;
  erro: string | null;
}

export interface AulaOrquestrada {
  id: string;
  turma_id: string;
  status: StatusAulaOrq;
  progresso_pct: number;
  criado_em: string;
  finalizado_em: string | null;
  disciplina: string;
  assunto: string;
  titulo_conteudo_base: string;
  possui_conteudo_base: boolean;
  conteudo_base_resumo: string;
  habilidades_bncc: string[];
  habilidades_detalhe: {
    codigo: string;
    unidade: string;
    objeto: string;
    para_o_professor: string;
  }[];
  habilidades_escolhidas: string[];
  suposicoes_bncc: string[];
  rodadas: number;
  modelos: Record<string, string>;
  restricoes: {
    total_alunos: number;
    alunos_sem_especificidade: number;
    duracao_min: number;
    recursos: RecursoOrq[];
    mediador: boolean;
    nivel_ruido_base: Nivel;
    teto_minutos_professor: number;
    total_cadeiras: number;
  };
  rascunho: Rascunho | null;
  pareceres: Parecer[];
  mural: Record<string, unknown>;
  replicas: Replica[];
  nao_avaliados: string[];
  degradado: boolean;
  juiz: SaidaJuiz | null;
  remanejamento: Remanejamento | null;
  documento_slides: DocumentoBaseSlides | null;
  mensagens: MensagemOrquestracao[];
  chamadas: ChamadaLLM[];
  etapas_ms: Record<string, number>;
  custo_total_usd: number;
  custo_total_brl: number;
  avisos: string[];
  erro: string | null;
  aula_base_id: string | null;
  ajustes_professor: string;
  validada_em: string | null;
  conteudo_base_texto: string;
}

export interface EventoAulaSSE {
  event_id: string;
  aula_id: string;
  tipo: string;
  status: StatusAulaOrq;
  progresso_pct: number;
  resumo: string;
  agente: string | null;
  emitido_em: string;
}

export interface StatusOrquestracao {
  schema_version: string;
  deepseek_ativo: boolean;
  provedor: string;
  modelo_rapido: string;
  modelo_visao: string;
  modelo_juiz: string;
  raciocinio_juiz: string;
  modelo_fallback: string;
  disciplinas_catalogo_bncc: string[];
}

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    cache: "no-store",
  });
  const reqId = response.headers.get("X-Request-ID") ?? "";
  if (!response.ok) {
    let payload: Record<string, unknown> = {};
    try {
      payload = (await response.json()) as Record<string, unknown>;
    } catch {
      payload = {};
    }
    throw new ApiRequestError(
      {
        code: typeof payload.code === "string" ? payload.code : "INTERNAL_ERROR",
        message:
          typeof payload.message === "string"
            ? payload.message
            : "Não foi possível concluir a requisição.",
      },
      response.status,
      reqId,
    );
  }
  const ct = response.headers.get("content-type") ?? "";
  if (ct.includes("application/json")) {
    return (await response.json()) as T;
  }
  return (await response.text()) as T;
}

export function obterStatusOrquestracao(): Promise<StatusOrquestracao> {
  return req<StatusOrquestracao>("/api/orquestracao/status");
}

export function analisarImagensSala(
  arquivos: File[],
  observacaoProfessor: string,
  salaSemPessoas: boolean,
): Promise<{ analise: AnaliseVisualSala; custo_usd: number }> {
  const form = new FormData();
  for (const arq of arquivos) {
    form.append("imagens", arq);
  }
  form.set("observacao_professor", observacaoProfessor);
  form.set("sala_sem_pessoas", String(salaSemPessoas));
  return req<{ analise: AnaliseVisualSala; custo_usd: number }>(
    "/api/orquestracao/salas/analisar-imagens",
    { method: "POST", body: form },
  );
}

export function extrairConteudoBase(
  arquivo: File,
): Promise<{ conteudo: ConteudoBaseExtraido }> {
  const form = new FormData();
  form.set("arquivo", arquivo);
  return req<{ conteudo: ConteudoBaseExtraido }>(
    "/api/orquestracao/conteudos-base/extrair",
    { method: "POST", body: form },
  );
}

export function criarTurmaOrquestrada(
  payload: TurmaFormularioPayload,
): Promise<{ turma: TurmaOrquestrada; custo_estrutura_usd: number }> {
  return req<{ turma: TurmaOrquestrada; custo_estrutura_usd: number }>(
    "/api/orquestracao/turmas",
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
  );
}

export function listarTurmasOrquestradas(): Promise<ListResponse<TurmaOrquestrada>> {
  return req<ListResponse<TurmaOrquestrada>>("/api/orquestracao/turmas");
}

export function obterTurmaOrquestrada(
  turmaId: string,
): Promise<{ turma: TurmaOrquestrada }> {
  return req<{ turma: TurmaOrquestrada }>(
    `/api/orquestracao/turmas/${encodeURIComponent(turmaId)}`,
  );
}

export function atualizarSalaTurma(
  turmaId: string,
  payload: {
    sala: SalaConfirmada;
    posicoes_alunos?: Record<string, Pos | null>;
    recursos?: RecursoOrq[];
    nivel_ruido_base?: Nivel;
  },
): Promise<{ turma: TurmaOrquestrada }> {
  return req<{ turma: TurmaOrquestrada }>(
    `/api/orquestracao/turmas/${encodeURIComponent(turmaId)}/sala`,
    {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
  );
}

export function iniciarAulaOrquestrada(
  turmaId: string,
  payload: {
    disciplina: string;
    assunto: string;
    conteudo_base: string;
    titulo_conteudo_base: string;
    rodadas: 1 | 2;
    habilidades_escolhidas: string[];
  },
): Promise<{ aula_id: string; status: StatusAulaOrq }> {
  return req<{ aula_id: string; status: StatusAulaOrq }>(
    `/api/orquestracao/turmas/${encodeURIComponent(turmaId)}/aulas`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    },
  );
}

export interface SugestaoHabilidade {
  codigo: string;
  ano: number;
  unidade: string;
  objeto: string;
  descricao: string;
  para_o_professor: string;
  motivo: string;
  aderencia: number;
}

export interface SugestoesBNCC {
  disciplina: string;
  serie: string;
  unidade_tematica: string;
  sugestoes: SugestaoHabilidade[];
  aviso: string;
}

export function sugerirHabilidadesBNCC(params: {
  disciplina: string;
  serie: string;
  assunto: string;
  tituloConteudoBase?: string;
}): Promise<SugestoesBNCC> {
  const q = new URLSearchParams({
    disciplina: params.disciplina,
    serie: params.serie,
    assunto: params.assunto,
  });
  if (params.tituloConteudoBase) {
    q.set("titulo_conteudo_base", params.tituloConteudoBase);
  }
  return req<SugestoesBNCC>(`/api/orquestracao/bncc/sugestoes?${q.toString()}`);
}

export function listarAulasOrquestradas(
  turmaId?: string,
): Promise<ListResponse<AulaOrquestrada>> {
  const q = turmaId ? `?turma_id=${encodeURIComponent(turmaId)}` : "";
  return req<ListResponse<AulaOrquestrada>>(`/api/orquestracao/aulas${q}`);
}

export function obterAulaOrquestrada(aulaId: string): Promise<AulaOrquestrada> {
  return req<AulaOrquestrada>(`/api/orquestracao/aulas/${encodeURIComponent(aulaId)}`);
}

export function baixarPlanoMarkdown(aulaId: string): Promise<string> {
  return req<string>(`/api/orquestracao/aulas/${encodeURIComponent(aulaId)}/plano.md`);
}

export function baixarSlidesMarkdown(aulaId: string): Promise<string> {
  return req<string>(
    `/api/orquestracao/aulas/${encodeURIComponent(aulaId)}/roteiro-slides.md`,
  );
}

export interface MaterialAvaliacao {
  schema_version: string;
  aula_id: string;
  lesson: LessonDocument;
}

/** Material da aula gerada, pronto para a Avaliação da aula (sem exportar PDF). */
export function criarMaterialAvaliacao(
  aulaId: string,
): Promise<MaterialAvaliacao> {
  return req<MaterialAvaliacao>(
    `/api/orquestracao/aulas/${encodeURIComponent(aulaId)}/material-avaliacao`,
    { method: "POST" },
  );
}

/** PDF do plano inclusivo (o mesmo documento de "Planejamento de Aula Para Neurodivergentes"). */
export async function baixarPlanoPdf(aulaId: string): Promise<Blob> {
  const response = await fetch(
    `${API_BASE}/api/orquestracao/aulas/${encodeURIComponent(aulaId)}/plano.pdf`,
    { cache: "no-store" },
  );
  if (!response.ok) {
    let payload: Record<string, unknown> = {};
    try {
      payload = (await response.json()) as Record<string, unknown>;
    } catch {
      payload = {};
    }
    throw new ApiRequestError(
      {
        code: typeof payload.code === "string" ? payload.code : "INTERNAL_ERROR",
        message:
          typeof payload.message === "string"
            ? payload.message
            : "Não foi possível baixar o plano.",
      },
      response.status,
      response.headers.get("X-Request-ID") ?? "",
    );
  }
  return response.blob();
}

export function validarPlano(
  aulaId: string,
): Promise<{ schema_version: string; aula: AulaOrquestrada }> {
  return req<{ schema_version: string; aula: AulaOrquestrada }>(
    `/api/orquestracao/aulas/${encodeURIComponent(aulaId)}/validar`,
    { method: "POST" },
  );
}

export interface RevisaoAceita {
  schema_version: string;
  aula_id: string;
  aula_base_id: string;
  status: StatusAulaOrq;
  events_url: string;
  result_url: string;
}

export function pedirAjustes(
  aulaId: string,
  ajustes: string,
  rodadas: 1 | 2 = 2,
): Promise<RevisaoAceita> {
  return req<RevisaoAceita>(
    `/api/orquestracao/aulas/${encodeURIComponent(aulaId)}/revisoes`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ajustes, rodadas }),
    },
  );
}

const EVENTOS_MARCO = new Set([
  "RASCUNHO_PRONTO",
  "AGENTE_PARECER",
  "MURAL_PUBLICADO",
  "AGENTE_REPLICA",
  "JUIZ_PRONTO",
  "SLIDES_PRONTOS",
  "CONCLUIDA",
  "FALHOU",
]);

const TIPOS_SSE = [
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
] as const;

export function useAulaOrquestradaStream(aulaId: string | null) {
  const [aula, setAula] = useState<AulaOrquestrada | null>(null);
  const [eventos, setEventos] = useState<EventoAulaSSE[]>([]);
  const [conectado, setConectado] = useState(false);
  const vistos = useRef(new Set<string>());

  const recarregar = useCallback(async (id: string) => {
    try {
      const atual = await obterAulaOrquestrada(id);
      setAula(atual);
    } catch {
      // Silencioso durante reconexão transitória.
    }
  }, []);

  useEffect(() => {
    if (!aulaId) {
      setAula(null);
      setEventos([]);
      setConectado(false);
      return;
    }
    let cancelado = false;
    vistos.current = new Set();
    setEventos([]);
    void recarregar(aulaId);

    const source = new EventSource(
      `${API_BASE}/api/orquestracao/aulas/${encodeURIComponent(aulaId)}/eventos`,
    );

    source.onopen = () => {
      if (!cancelado) setConectado(true);
    };

    const tratar = (ev: MessageEvent<string>) => {
      if (cancelado) return;
      try {
        const dado = JSON.parse(ev.data) as EventoAulaSSE;
        if (vistos.current.has(dado.event_id)) return;
        vistos.current.add(dado.event_id);
        setEventos((prev) => [...prev, dado]);
        setAula((prev) =>
          prev
            ? {
                ...prev,
                status: dado.status,
                progresso_pct: Math.max(prev.progresso_pct, dado.progresso_pct),
              }
            : prev,
        );
        if (EVENTOS_MARCO.has(dado.tipo)) {
          void recarregar(aulaId);
        }
        if (dado.tipo === "CONCLUIDA" || dado.tipo === "FALHOU") {
          setConectado(false);
          source.close();
        }
      } catch {
        // Ignora pacotes malformados.
      }
    };

    for (const t of TIPOS_SSE) {
      source.addEventListener(t, tratar as EventListener);
    }

    source.onerror = () => {
      if (cancelado) return;
      setConectado(false);
      void recarregar(aulaId);
    };

    return () => {
      cancelado = true;
      source.close();
    };
  }, [aulaId, recarregar]);

  return { aula, eventos, conectado, recarregar: () => (aulaId ? recarregar(aulaId) : Promise.resolve()) };
}
