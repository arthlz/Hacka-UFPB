import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

import { describe, expect, it } from "vitest";

import type {
  ClassroomContext,
  ClassroomLayout,
  Placement,
  StudentProfile,
} from "../../types/domain";
import {
  AVATAR_COUNT,
  avatarOf,
  buildSeats,
  defaultFeatures,
  moveStudent,
  readCanvas,
  seatGrid,
  toRoomMap,
  withSeats,
} from "../room";

const classroom = {
  id: "cls_1",
  student_count: 28,
  available_resources: ["whiteboard"],
} as unknown as ClassroomContext;

const student = (id: string) => ({ id, pseudonym: "[ALUNO_A]" }) as unknown as StudentProfile;

const place = (student_id: string, seat: string | null): Placement => ({
  student_id,
  seat,
  zone_id: null,
  group: null,
  description: null,
});

describe("carteiras da sala", () => {
  it("faz a mesma conta do leitor de fotos do backend", () => {
    // A tabela é gerada de agents/room_reader.seat_grid; um teste do backend cobra o outro lado.
    const table = JSON.parse(
      readFileSync(
        fileURLToPath(new URL("../../../../fixtures/seat_grid.json", import.meta.url)),
        "utf-8",
      ),
    ) as Record<string, [number, number]>;
    expect(Object.keys(table)).toHaveLength(60);
    for (const [count, [rows, cols]] of Object.entries(table)) {
      expect([count, seatGrid(Number(count))]).toEqual([count, { rows, cols }]);
    }
  });

  it("senta primeiro na frente e no centro quem ainda não tem lugar", () => {
    const features = { ...defaultFeatures(classroom), rows: 2, cols: 4 };
    const seated = withSeats(features, [], [student("a"), student("b"), student("c")]);
    expect(seated.map((item) => item.seat)).toEqual(["f1c2", "f1c3", "f1c1"]);
  });

  it("mantém o lugar válido e descarta lugar repetido, fora da sala ou de quem saiu", () => {
    const features = { ...defaultFeatures(classroom), rows: 2, cols: 2 };
    const seated = withSeats(
      features,
      [place("a", "f2c2"), place("b", "f2c2"), place("c", "f9c9"), place("saiu", "f1c1")],
      [student("a"), student("b"), student("c")],
    );
    expect(Object.fromEntries(seated.map((item) => [item.student_id, item.seat]))).toEqual({
      a: "f2c2",
      b: "f1c1",
      c: "f1c2",
    });
  });

  it("troca dois alunos de lugar quando o destino está ocupado", () => {
    const moved = moveStudent([place("a", "f1c1"), place("b", "f1c2")], "a", "f1c2");
    expect(moved.map((item) => [item.student_id, item.seat])).toEqual([
      ["a", "f1c2"],
      ["b", "f1c1"],
    ]);
  });

  it("preenche as carteiras restantes com colegas sem perfil, até a lotação", () => {
    const features = { ...defaultFeatures(classroom), rows: 2, cols: 3 };
    const seats = buildSeats(features, 4, [place("a", "f1c2")], [student("a")]);
    expect(seats).toHaveLength(6);
    expect(seats.filter((seat) => seat.student).map((seat) => seat.id)).toEqual(["f1c2"]);
    expect(seats.filter((seat) => seat.classmate)).toHaveLength(3);
    expect(seats.every((seat) => seat.x > 0 && seat.x < 100 && seat.y <= 100)).toBe(true);
  });
});

describe("mapa guardado no servidor", () => {
  it("lê um mapa antigo ou estragado sem quebrar", () => {
    const layout = {
      room_map: {
        canvas: {
          features: { rows: 99, cols: "x", door: "teto", lighting: "dim", board: false },
          confirmed: "sim",
          avatars: { stu_1: 40, stu_2: "x" },
          reading: { photo_count: "duas" },
        },
      },
    } as unknown as ClassroomLayout;
    const canvas = readCanvas(layout, classroom);
    expect(canvas.features.rows).toBe(8);
    expect(canvas.features.cols).toBe(seatGrid(28).cols);
    expect(canvas.features.door).toBe("right");
    expect(canvas.features.lighting).toBe("dim");
    expect(canvas.features.board).toBe(false);
    expect(canvas.confirmed).toBe(false);
    expect(canvas.avatars).toEqual({ stu_1: AVATAR_COUNT });
    expect(canvas.reading).toBeNull();
  });

  it("sem mapa salvo, parte da turma e fica por confirmar", () => {
    const canvas = readCanvas(null, classroom);
    expect(canvas.features).toEqual(defaultFeatures(classroom));
    expect(canvas.confirmed).toBe(false);
  });

  it("preserva zonas, recursos e chaves de outras telas ao salvar", () => {
    const canvas = readCanvas(null, classroom);
    const previous = {
      zones: [{ id: "porta", label: "Porta", condition: null }],
      resources: [{ resource: "printed_handouts", quantity: 14, used_by: "dupla" }],
      placements: [],
      canvas: { outra_tela: true, confirmed: false },
    };
    const saved = toRoomMap({ ...canvas, confirmed: true }, [place("a", "f1c1")], previous);
    expect(saved.zones).toEqual(previous.zones);
    expect(saved.resources).toEqual(previous.resources);
    expect(saved.canvas).toMatchObject({ outra_tela: true, confirmed: true, version: 1 });
    expect(saved.placements).toHaveLength(1);
  });

  it("dá a cada perfil uma aparência estável, e respeita a escolhida", () => {
    const canvas = readCanvas(null, classroom);
    const first = avatarOf("stu_abc", canvas);
    expect(first).toBe(avatarOf("stu_abc", canvas));
    expect(first).toBeGreaterThanOrEqual(1);
    expect(first).toBeLessThanOrEqual(AVATAR_COUNT);
    expect(avatarOf("stu_abc", { ...canvas, avatars: { stu_abc: 7 } })).toBe(7);
  });
});
