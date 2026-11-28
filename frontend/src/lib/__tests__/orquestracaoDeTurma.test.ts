import { describe, expect, it } from "vitest";

import type {
  ClassroomContext,
  Placement,
  StudentProfile,
} from "../../types/domain";
import type { RoomCanvas } from "../room";
import {
  nomesPorAlias,
  payloadDaTurma,
  placementsDoRemanejamento,
  salaDaTurma,
} from "../orquestracaoDeTurma";

const classroom: ClassroomContext = {
  schema_version: "1.0",
  id: "cls_1",
  name: "8º B",
  grade_level: "8º Ano EF",
  subject: "Matemática",
  duration_minutes: 50,
  student_count: 30,
  noise_level: "high",
  available_resources: ["whiteboard", "printed_handouts", "projector"],
  teaching_assistant_present: true,
  notes: "",
  is_preset: false,
};

const canvas: RoomCanvas = {
  version: 1,
  features: {
    rows: 5,
    cols: 6,
    board: true,
    teacher_desk: true,
    door: "right",
    windows: "left",
    window_count: 2,
    floor: "wood",
    lighting: "even",
    glare: "none",
    outlets: true,
  },
  confirmed: true,
  avatars: {},
  reading: null,
};

function student(id: string, cognitive: string): StudentProfile {
  return {
    schema_version: "1.0",
    id,
    classroom_id: "cls_1",
    pseudonym: "[ALUNO_A]",
    display_label: `Aluno — ${cognitive}`,
    cognitive_profile: cognitive,
    teacher_observations: "Precisa de pausa curta entre blocos.",
    sensory_triggers: ["ruído alto"],
    gap_map: {
      schema_version: "1.0",
      mastered_skills: ["frações"],
      error_patterns: [
        {
          topic: "equação",
          barrier_type: "WORKING_MEMORY",
          severity: "HIGH",
          evidence: [
            {
              source: "teacher_observation",
              question_id: null,
              page_index: null,
              excerpt: "troca o sinal ao passar para o outro lado",
              note: "",
            },
          ],
          confidence: 0.8,
        },
      ],
      recommended_scaffolding: ["passos numerados", "exemplo resolvido"],
      source_exam_id: null,
      extraction_notes: [],
    },
    data_origin: "teacher_input",
    is_preset: false,
    created_at: "2026-11-28T00:00:00Z",
  };
}

const placements: Placement[] = [
  {
    student_id: "stu_1",
    seat: "f1c2",
    zone_id: "quadro",
    group: "dupla 1",
    description: "perto do quadro",
  },
];

describe("payloadDaTurma", () => {
  it("reaproveita sala, recursos e a posição do aluno", () => {
    const payload = payloadDaTurma(classroom, canvas, placements, [
      student("stu_1", "TEA Nível 1"),
    ]);

    expect(payload.nome).toBe("8º B");
    expect(payload.serie).toBe("8º Ano EF");
    expect(payload.total_alunos).toBe(30);
    expect(payload.mediador).toBe(true);
    expect(payload.recursos).toEqual([
      "quadro",
      "copias_impressas",
      "projetor",
    ]);
    expect(payload.nivel_ruido_base).toBe("alto");
    expect(payload.sala.grade).toEqual({ cols: 6, filas: 5 });
    expect(payload.sala.estruturas.map((item) => item.tipo)).toEqual(
      expect.arrayContaining(["quadro", "mesa_professor", "porta", "janela", "projetor"]),
    );
    expect(payload.quantidade_com_especificidade).toBe(1);
    expect(payload.alunos[0].posicao).toEqual({ col: 1, fila: 0 });
    expect(payload.alunos[0].descricao).toContain("memória de trabalho");
    expect(payload.alunos[0].descricao).toContain("Apoios que funcionam");
    expect(payload.descricao_turma.length).toBeGreaterThanOrEqual(10);
    expect(payload.dinamica_sala.length).toBeGreaterThanOrEqual(10);
  });

  it("limita a especificidade a 12 alunos e nunca passa do total da turma", () => {
    const muitos = Array.from({ length: 20 }, (_, index) =>
      student(`stu_${index + 1}`, "Dislexia"),
    );
    const payload = payloadDaTurma(classroom, canvas, [], muitos);
    expect(payload.quantidade_com_especificidade).toBe(12);
    expect(payload.alunos).toHaveLength(12);

    const salaPequena = { ...classroom, student_count: 5 };
    const cinco = payloadDaTurma(salaPequena, canvas, [], muitos);
    expect(cinco.quantidade_com_especificidade).toBe(5);
  });

  it("clampa a grade para o mínimo que a orquestração aceita", () => {
    const minuscula: RoomCanvas = {
      ...canvas,
      features: { ...canvas.features, rows: 1, cols: 1 },
    };
    expect(salaDaTurma(minuscula, classroom).grade).toEqual({
      cols: 2,
      filas: 2,
    });
  });
});

describe("placementsDoRemanejamento", () => {
  it("aplica o assento proposto mantendo zona e grupo", () => {
    const alunos = [student("stu_1", "TEA Nível 1")];
    const novos = placementsDoRemanejamento(
      placements,
      alunos,
      { ALUNO_01: { col: 4, fila: 2 } },
      { ...salaDaTurma(canvas, classroom) },
    );
    expect(novos[0]).toEqual({
      student_id: "stu_1",
      seat: "f3c5",
      zone_id: "quadro",
      group: "dupla 1",
      description: "perto do quadro",
    });
  });

  it("mantém o assento antigo quando a posição sai da grade", () => {
    const alunos = [student("stu_1", "TEA Nível 1")];
    const novos = placementsDoRemanejamento(
      placements,
      alunos,
      { ALUNO_01: { col: 99, fila: 99 } },
      salaDaTurma(canvas, classroom),
    );
    expect(novos[0].seat).toBe("f1c2");
  });
});

describe("nomesPorAlias", () => {
  it("associa o nome local ao alias que o motor usa", () => {
    const alunos = [student("stu_1", "TEA"), student("stu_2", "Dislexia")];
    expect(nomesPorAlias(alunos, { stu_1: "Ana", stu_2: "  " })).toEqual({
      ALUNO_01: "Ana",
    });
  });
});
