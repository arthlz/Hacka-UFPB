import type { ClassroomResource, NoiseLevel } from "../types/domain";

// Vocabulário do professor. Códigos e enums do backend não aparecem na tela:
// passam por aqui antes.

export const RESOURCE_LABELS: Record<ClassroomResource, string> = {
  whiteboard: "Quadro branco",
  printed_handouts: "Material impresso",
  projector: "Projetor",
  internet: "Internet",
  individual_tablets: "Tablets individuais",
  audio_system: "Caixa de som",
};

export const NOISE_LABELS: Record<NoiseLevel, string> = {
  low: "Baixo",
  moderate: "Moderado",
  high: "Alto",
};

export const RISK_LABELS: Record<string, string> = {
  HIGH: "alto",
  MEDIUM: "médio",
  LOW: "baixo",
};

/** Concorda com "dificuldade". */
export const DIFFICULTY_LABELS: Record<string, string> = {
  HIGH: "alta",
  MEDIUM: "média",
  LOW: "baixa",
};

export const BARRIER_LABELS: Record<string, string> = {
  PREREQUISITE_GAP: "pré-requisito",
  TEXT_COMPREHENSION: "compreensão de texto",
  WORKING_MEMORY: "memória de trabalho",
  SENSORY_OVERLOAD: "sobrecarga sensorial",
  ATTENTION_REGULATION: "regulação de atenção",
};

export const PRIORITY_LABELS: Record<string, string> = {
  MUST: "Essencial",
  SHOULD: "Recomendado",
  NICE: "Se der tempo",
};

export const TEXT_QUALITY_LABELS: Record<string, string> = {
  GOOD: "Texto legível",
  PARTIAL: "Texto lido em parte",
  POOR: "Texto difícil de ler",
};

export const MATERIAL_KIND_LABELS: Record<string, string> = {
  LESSON: "Aula",
  EXAM: "Prova",
  SHEET: "Folha",
};

export const MATERIAL_ROLE_LABELS: Record<string, string> = {
  LESSON: "Aula",
  REFERENCE: "Referência",
  EVIDENCE: "Evidência",
};

export const SHEET_KIND_LABELS: Record<string, string> = {
  BASE: "Folha-base",
  ADAPTED: "Versão personalizada",
};

export const SHEET_STATUS_LABELS: Record<string, string> = {
  DRAFT: "Rascunho",
  APPROVED: "Aprovada",
};

export const OUTCOME_LABELS: Record<string, string> = {
  YES: "Sim",
  PARTIALLY: "Em parte",
  NO: "Não",
};

export const AUTONOMY_LABELS: Record<string, string> = {
  TO_VERIFY: "A verificar",
  WITH_SUPPORT: "Com apoio",
  AUTONOMOUS: "Com autonomia",
};

export const SUGGESTION_STATUS_LABELS: Record<string, string> = {
  PENDING: "Aguardando decisão",
  APPROVED: "Aprovada",
  REJECTED: "Rejeitada",
};

export const ACCOUNT_SOURCE_LABELS: Record<string, string> = {
  TEXT: "Escrito",
  AUDIO: "Falado",
};

export const BASIS_KIND_LABELS: Record<string, string> = {
  ADAPTATION: "Adaptação",
  PARTICIPATION: "Participação",
  ACCOUNT: "Relato",
};

export const RULE_LABELS: Record<string, string> = {
  NO_INTERNET_APPS: "Nada que dependa de internet",
  NO_PROJECTOR_VISUAL: "Nada projetado",
  NO_INDIVIDUAL_DEVICES: "Sem tablet ou celular por aluno",
  NO_PRINT_WITHOUT_HANDOUTS: "Sem folhas impressas",
  NO_AUDIO_WITHOUT_SYSTEM: "Sem áudio para a turma",
  NO_WHITEBOARD: "Sem quadro",
  NO_SPECIALIST_REQUIRED: "Sem depender de especialista em sala",
  NO_NEW_MEDICAL_DIAGNOSIS: "Sem sugerir diagnóstico",
  TIME_BUDGET: "Tudo precisa caber no tempo da aula",
  QUIET_ROOM_REQUIRED: "Sem sala silenciosa de apoio",
  NO_LONG_1ON1: "Sem atendimento individual acima de 2 min",
};

/** `[ALUNO_A]` vira "Aluno A". O token continua nos dados e na conferência de privacidade. */
export function studentName(pseudonym: string): string {
  const match = pseudonym.match(/^\[?ALUNO_([A-Z0-9]+)\]?$/i);
  if (match) return `Aluno ${match[1].toUpperCase()}`;
  if (/^turma$/i.test(pseudonym)) return "Turma toda";
  return pseudonym;
}

/** "A, B e C" */
export function joinList(items: string[]): string {
  if (items.length <= 1) return items.join("");
  return `${items.slice(0, -1).join(", ")} e ${items[items.length - 1]}`;
}

/** "Alunos A, B e C" a partir dos pseudônimos. */
export function studentNames(pseudonyms: string[]): string {
  const names = pseudonyms.map(studentName);
  const letters = names.map((name) => name.match(/^Aluno (.+)$/)?.[1]);
  if (names.length > 1 && letters.every(Boolean)) {
    return `Alunos ${joinList(letters.sort() as string[])}`;
  }
  return joinList(names);
}

/** Tira o parêntese descritivo do nome da sala para caber numa frase. */
export function roomShortName(name: string): string {
  return name.replace(/\s*\([^)]*\)\s*$/, "");
}

export function resourceList(resources: ClassroomResource[]): string {
  if (!resources.length) return "nenhum recurso";
  return joinList(
    resources.map((item) => (RESOURCE_LABELS[item] ?? item).toLowerCase()),
  );
}
