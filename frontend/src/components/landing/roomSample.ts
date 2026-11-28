import { studentName } from "../../lib/labels";
import { buildSeats, withSeats } from "../../lib/room";
import type { SamplePage } from "../../lib/sample";
import type { RoomFeatures, StudentProfile } from "../../types/domain";
import type { SceneBubble, SceneTeacher } from "../room/RoomScene";

// As duas salas do seed, desenhadas com as mesmas regras do mapa de /planejar.
export const ROOM_A: RoomFeatures = {
  rows: 5,
  cols: 8,
  board: true,
  teacher_desk: true,
  door: "right",
  windows: "left",
  window_count: 2,
  floor: "wood",
  lighting: "even",
  glare: "none",
  outlets: true,
};

export const ROOM_B: RoomFeatures = {
  rows: 4,
  cols: 7,
  board: true,
  teacher_desk: true,
  door: "right",
  windows: "left",
  window_count: 2,
  floor: "tile",
  lighting: "bright",
  glare: "board",
  outlets: true,
};

function profile(id: string, letter: string, cognitive: string): StudentProfile {
  return {
    schema_version: "1.0",
    id,
    classroom_id: null,
    pseudonym: `[ALUNO_${letter}]`,
    display_label: `Aluno ${letter}`,
    cognitive_profile: cognitive,
    teacher_observations: "",
    sensory_triggers: [],
    gap_map: {
      schema_version: "1.0",
      mastered_skills: [],
      error_patterns: [],
      recommended_scaffolding: [],
      source_exam_id: null,
      extraction_notes: [],
    },
    data_origin: "preset",
    is_preset: true,
    created_at: "2026-01-01T00:00:00.000Z",
  };
}

/** Os três alunos acompanhados na demonstração, como na sala de exemplo do app. */
export const TRACKED = [
  profile("amostra-a", "A", "TEA Nível 1"),
  profile("amostra-b", "B", "Dislexia"),
  profile("amostra-c", "C", "Defasagem em pré-requisitos"),
];

// O que o professor escreveria no quadro nesta página. É apresentação: o plano
// do servidor entra no app, não aqui.
const BOARD_TEXT: Record<number, string> = {
  1: "1. Ler 2. Marcar",
  2: "Igualdade",
  3: "x+2x−6=18",
  4: "x/2 = 5",
  5: "Duplas: 2 exemplos",
  6: "Criem o problema",
};

function poseFor(uses: string[]): SceneTeacher["pose"] {
  if (uses.includes("material impresso")) return "sheet";
  if (uses.includes("quadro branco") || uses.includes("projetor")) return "marker";
  return "standing";
}

export interface SampleScene {
  seats: ReturnType<typeof buildSeats>;
  bubbles: Record<string, SceneBubble>;
  teacher: SceneTeacher;
  boardText: string;
  caption: string;
  stuckIds: string[];
}

/** Monta a cena da turma para uma página: quem trava, quem acompanha e o que o professor faz. */
export function sampleScene(
  features: RoomFeatures,
  studentCount: number,
  page: SamplePage,
): SampleScene {
  const seats = buildSeats(
    features,
    studentCount,
    withSeats(features, [], TRACKED),
    TRACKED,
  );
  const stuckIds = TRACKED.filter((student) =>
    page.stuck.includes(studentName(student.pseudonym)),
  ).map((student) => student.id);
  const bubbles: Record<string, SceneBubble> = {};
  for (const student of TRACKED) {
    const stuck = stuckIds.includes(student.id);
    bubbles[student.id] = stuck
      ? { tone: "stuck", label: "travou nesta página" }
      : { tone: "ok", label: "acompanhou a aula" };
  }
  const names = page.stuck.join(", ");
  return {
    seats,
    bubbles,
    teacher: { pose: poseFor(page.action.uses) },
    boardText: BOARD_TEXT[page.page] ?? "",
    stuckIds,
    caption:
      stuckIds.length === 0
        ? `Sala de ${studentCount} alunos. Nesta página ninguém trava. O professor ${
            poseFor(page.action.uses) === "sheet" ? "entrega a folha impressa" : "escreve no quadro"
          }.`
        : `Sala de ${studentCount} alunos. Nesta página ${names} ${
            stuckIds.length === 1 ? "trava" : "travam"
          }. O professor ${
            poseFor(page.action.uses) === "sheet"
              ? "entrega a folha impressa"
              : poseFor(page.action.uses) === "marker"
                ? "escreve no quadro"
                : "acompanha a turma em pé"
          }.`,
  };
}
