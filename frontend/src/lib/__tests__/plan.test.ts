import { describe, expect, it } from "vitest";

import type { JudgeSynthesisOutput } from "../../types/domain";
import { parseRejected, parseTimeline, slotsFor } from "../plan";

function plan(text: string, pages: number[]): JudgeSynthesisOutput {
  return {
    consolidated_lesson_plan: text,
    page_by_page_plan: pages.map((page_index) => ({
      page_index,
      adapted_plan_for_page: `Página ${page_index} adaptada`,
    })),
  } as unknown as JudgeSynthesisOutput;
}

describe("roteiro cronometrado", () => {
  it("lê as faixas do plano e separa as notas", () => {
    const { slots, notes } = parseTimeline(
      "00–05 min · Página 1: Roteiro numerado.\n05-15 min · Página 2: Vídeo curto.\n\nRitmo estimado: 48 min.",
    );
    expect(slots).toEqual([
      { page: 1, start: 0, end: 5, summary: "Roteiro numerado." },
      { page: 2, start: 5, end: 15, summary: "Vídeo curto." },
    ]);
    expect(notes).toEqual(["Ritmo estimado: 48 min."]);
  });

  it("aceita o formato antigo, com a duração entre parênteses", () => {
    const { slots } = parseTimeline("Página 1 (10 min): Abertura\nPágina 2 (15 min): Prática");
    expect(slots.map((slot) => [slot.start, slot.end])).toEqual([
      [0, 10],
      [10, 25],
    ]);
  });

  it("usa o roteiro quando ele cobre todas as páginas", () => {
    const slots = slotsFor(
      plan("00–20 min · Página 1: A.\n20–50 min · Página 2: B.", [2, 1]),
      50,
    );
    expect(slots.map((slot) => [slot.page, slot.start, slot.end])).toEqual([
      [1, 0, 20],
      [2, 20, 50],
    ]);
  });

  it("sem roteiro completo, divide a aula em partes iguais", () => {
    const slots = slotsFor(plan("00–20 min · Página 1: A.", [1, 2, 3]), 50);
    expect(slots.map((slot) => [slot.page, slot.start, slot.end])).toEqual([
      [1, 0, 17],
      [2, 17, 33],
      [3, 33, 50],
    ]);
    expect(slots[0].summary).toBe("Página 1 adaptada");
  });
});

describe("ideias descartadas", () => {
  it("separa onde, a ideia, o motivo e a alternativa, sem o código da regra", () => {
    expect(
      parseRejected(
        "Páginas 2, 5 · Vídeo no celular: vetado por NO_INDIVIDUAL_DEVICES (não há aparelho por aluno). No lugar: leitura em dupla.",
      ),
    ).toEqual({
      where: "Páginas 2, 5",
      idea: "Vídeo no celular",
      reason: "não há aparelho por aluno",
      instead: "leitura em dupla",
    });
  });

  it("devolve o texto inteiro quando o formato é outro", () => {
    expect(parseRejected("Sugestão fora do padrão")).toEqual({
      where: null,
      idea: "Sugestão fora do padrão",
      reason: null,
      instead: null,
    });
  });
});
