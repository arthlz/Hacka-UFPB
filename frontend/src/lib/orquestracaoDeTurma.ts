import type {
  ClassroomContext,
  ClassroomResource,
  Placement,
  StudentProfile,
} from "../types/domain";
import type {
  Estrutura,
  Nivel,
  Pos,
  RecursoOrq,
  SalaConfirmada,
  TurmaFormularioPayload,
} from "./orquestracaoApi";
import type { RoomCanvas } from "./room";

// Liga a turma da área de trabalho (sala + alunos) ao formulário da
// orquestração. A professora não redigita nada: só a aula muda.

const RECURSOS: Record<ClassroomResource, RecursoOrq> = {
  whiteboard: "quadro",
  printed_handouts: "copias_impressas",
  projector: "projetor",
  internet: "internet",
  individual_tablets: "tablets",
  audio_system: "caixa_som",
};

const RUIDOS: Record<ClassroomContext["noise_level"], Nivel> = {
  low: "baixo",
  moderate: "medio",
  high: "alto",
};

const BARREIRAS: Record<string, string> = {
  PREREQUISITE_GAP: "pré-requisito",
  TEXT_COMPREHENSION: "compreensão de texto",
  WORKING_MEMORY: "memória de trabalho",
  SENSORY_OVERLOAD: "sobrecarga sensorial",
  ATTENTION_REGULATION: "regulação da atenção",
};

const LIMITE_ESPECIFICIDADE = 12;
const CHAVE = "simulador.orquestracao.v1";

export interface VinculoTurma {
  turmaId: string;
  fingerprint: string;
  aulaId: string | null;
  /** A última aula gerada para esta turma chegou ao plano final. */
  planoGerado?: boolean;
}

function mapaLocal(): Record<string, VinculoTurma> {
  if (typeof window === "undefined") return {};
  try {
    const bruto = window.localStorage.getItem(CHAVE);
    return bruto ? (JSON.parse(bruto) as Record<string, VinculoTurma>) : {};
  } catch {
    return {};
  }
}

export function lerVinculo(classroomId: string): VinculoTurma | null {
  const vinculo = mapaLocal()[classroomId];
  return vinculo?.turmaId ? vinculo : null;
}

export function salvarVinculo(classroomId: string, vinculo: VinculoTurma): void {
  if (typeof window === "undefined") return;
  try {
    window.localStorage.setItem(
      CHAVE,
      JSON.stringify({ ...mapaLocal(), [classroomId]: vinculo }),
    );
  } catch {
    // Sem armazenamento, a próxima visita recria a turma; nada se perde no servidor.
  }
}

export function recursosDaSala(
  recursos: ClassroomContext["available_resources"],
): RecursoOrq[] {
  const mapeados = recursos
    .map((recurso) => RECURSOS[recurso])
    .filter((recurso): recurso is RecursoOrq => Boolean(recurso));
  return mapeados.length ? mapeados : ["quadro"];
}

export function nivelDaSala(ruido: ClassroomContext["noise_level"]): Nivel {
  return RUIDOS[ruido] ?? "medio";
}

function estruturasDaSala(
  canvas: RoomCanvas,
  classroom: ClassroomContext,
): Estrutura[] {
  const estruturas: Estrutura[] = [];
  if (canvas.features.board) {
    estruturas.push({ tipo: "quadro", parede: "frente", trecho: "inteiro" });
  }
  if (canvas.features.teacher_desk) {
    estruturas.push({
      tipo: "mesa_professor",
      parede: "frente",
      trecho: "inteiro",
    });
  }
  if (canvas.features.door !== "none") {
    estruturas.push({
      tipo: "porta",
      parede: canvas.features.door === "left" ? "esquerda" : "direita",
      trecho: "inteiro",
    });
  }
  if (canvas.features.windows !== "none") {
    const parede = canvas.features.windows === "left" ? "esquerda" : "direita";
    const quantidade = Math.max(1, canvas.features.window_count);
    for (let i = 1; i <= quantidade; i += 1) {
      estruturas.push({
        tipo: "janela",
        parede,
        trecho: "inteiro",
        descricao: `Janela ${i}`,
      });
    }
  }
  if (classroom.available_resources.includes("projector")) {
    estruturas.push({ tipo: "projetor", parede: "frente", trecho: "inteiro" });
  }
  return estruturas;
}

export function salaDaTurma(
  canvas: RoomCanvas,
  classroom: ClassroomContext,
): SalaConfirmada {
  const grade = {
    cols: Math.max(2, canvas.features.cols),
    filas: Math.max(2, canvas.features.rows),
  };
  return {
    total_cadeiras: Math.max(1, grade.cols * grade.filas),
    grade,
    estruturas: estruturasDaSala(canvas, classroom),
    celulas_bloqueadas: [],
    carteiras_moveis: true,
    ancora: null,
    origem_layout: "manual",
  };
}

function textoDoAluno(student: StudentProfile): string {
  const partes = [
    student.cognitive_profile,
    student.teacher_observations,
    student.sensory_triggers.length
      ? `Gatilhos sensoriais: ${student.sensory_triggers.join("; ")}.`
      : "",
    student.gap_map.mastered_skills.length
      ? `Já faz bem: ${student.gap_map.mastered_skills.join("; ")}.`
      : "",
    ...student.gap_map.error_patterns.map((padrao) => {
      const barreira = BARREIRAS[padrao.barrier_type] ?? padrao.barrier_type;
      const evidencia = padrao.evidence[0]?.excerpt;
      return `Onde trava: ${padrao.topic} (${barreira})${evidencia ? `; evidência: ${evidencia}` : ""}.`;
    }),
    student.gap_map.recommended_scaffolding.length
      ? `Apoios que funcionam: ${student.gap_map.recommended_scaffolding.join("; ")}.`
      : "",
  ]
    .map((parte) => parte.trim())
    .filter(Boolean);
  const texto = partes.join(" ").trim();
  return texto.length >= 10
    ? texto
    : "Aluno acompanhado de perto pela professora, sem detalhes adicionais.";
}

function assentoParaPos(seat: string | null, sala: SalaConfirmada): Pos | null {
  const partes = seat?.match(/^f(\d+)c(\d+)$/);
  if (!partes) return null;
  const fila = Number(partes[1]) - 1;
  const col = Number(partes[2]) - 1;
  return col >= 0 && col < sala.grade.cols && fila >= 0 && fila < sala.grade.filas
    ? { col, fila }
    : null;
}

function posParaAssento(pos: Pos, sala: SalaConfirmada): string | null {
  return pos.col >= 0 &&
    pos.col < sala.grade.cols &&
    pos.fila >= 0 &&
    pos.fila < sala.grade.filas
    ? `f${pos.fila + 1}c${pos.col + 1}`
    : null;
}

export function payloadDaTurma(
  classroom: ClassroomContext,
  canvas: RoomCanvas,
  placements: Placement[],
  students: StudentProfile[],
): TurmaFormularioPayload {
  const sala = salaDaTurma(canvas, classroom);
  const porAluno = new Map(placements.map((item) => [item.student_id, item]));
  const comEspecificidade = students.slice(
    0,
    Math.min(LIMITE_ESPECIFICIDADE, classroom.student_count),
  );
  const descricaoTurma =
    classroom.notes.trim().length >= 10
      ? classroom.notes.trim()
      : `Turma de ${classroom.grade_level} em ${classroom.subject}, com ${classroom.student_count} alunos.`;
  const recursos = recursosDaSala(classroom.available_resources);
  return {
    nome: classroom.name,
    serie: classroom.grade_level,
    total_alunos: classroom.student_count,
    duracao_min: Math.min(200, Math.max(20, classroom.duration_minutes)),
    mediador: classroom.teaching_assistant_present,
    recursos,
    nivel_ruido_base: nivelDaSala(classroom.noise_level),
    descricao_turma: descricaoTurma,
    dinamica_sala: `Aula de ${classroom.duration_minutes} minutos, ruído ${nivelDaSala(classroom.noise_level)} e os recursos disponíveis na sala.`,
    sala,
    quantidade_com_especificidade: comEspecificidade.length,
    alunos: comEspecificidade.map((student) => ({
      descricao: textoDoAluno(student),
      posicao: assentoParaPos(porAluno.get(student.id)?.seat ?? null, sala),
    })),
  };
}

export function fingerprintDaTurma(payload: TurmaFormularioPayload): string {
  // Mudar de carteira (inclusive ao aplicar o mapa do plano) não invalida o plano.
  return JSON.stringify({
    ...payload,
    alunos: payload.alunos.map(({ posicao: _posicao, ...aluno }) => aluno),
  });
}

export function nomesPorAlias(
  students: StudentProfile[],
  names: Record<string, string>,
): Record<string, string> {
  const mapa: Record<string, string> = {};
  students.slice(0, LIMITE_ESPECIFICIDADE).forEach((student, index) => {
    const alias = `ALUNO_${String(index + 1).padStart(2, "0")}`;
    const nome = names[student.id]?.trim();
    if (nome) mapa[alias] = nome;
  });
  return mapa;
}

export function placementsDoRemanejamento(
  placements: Placement[],
  students: StudentProfile[],
  layoutDepois: Record<string, Pos>,
  sala: SalaConfirmada,
): Placement[] {
  const porAluno = new Map(placements.map((item) => [item.student_id, item]));
  return students.map((student, index) => {
    const atual = porAluno.get(student.id);
    const pos = layoutDepois[`ALUNO_${String(index + 1).padStart(2, "0")}`];
    const assento = pos ? posParaAssento(pos, sala) : null;
    return {
      student_id: student.id,
      seat: assento ?? atual?.seat ?? null,
      zone_id: atual?.zone_id ?? null,
      group: atual?.group ?? null,
      description: atual?.description ?? null,
    };
  });
}
