import type { ClassroomResource } from "../types/domain";

export const RESOURCE_LABELS: Record<ClassroomResource, string> = {
  whiteboard: "Quadro branco",
  printed_handouts: "Material impresso",
  projector: "Projetor",
  internet: "Internet",
  individual_tablets: "Tablets individuais",
  audio_system: "Caixa de som",
};

export const RISK_LABELS: Record<string, string> = {
  HIGH: "ALTO",
  MEDIUM: "MÉDIO",
  LOW: "BAIXO",
};

export const BARRIER_LABELS: Record<string, string> = {
  PREREQUISITE_GAP: "Pré-requisito",
  TEXT_COMPREHENSION: "Compreensão de texto",
  WORKING_MEMORY: "Memória de trabalho",
  SENSORY_OVERLOAD: "Sobrecarga sensorial",
  ATTENTION_REGULATION: "Regulação de atenção",
};
