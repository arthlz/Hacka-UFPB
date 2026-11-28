import type { JudgeSynthesisOutput } from "../types/domain";

export interface PlanSlot {
  page: number;
  start: number;
  end: number;
  summary: string;
}

/** Lê o roteiro cronometrado do plano ("05–15 min · Página 2: …"). */
export function parseTimeline(text: string): {
  slots: PlanSlot[];
  notes: string[];
} {
  const slots: PlanSlot[] = [];
  const notes: string[] = [];
  let cursor = 0;
  for (const raw of text.split("\n")) {
    const line = raw.trim();
    if (!line) continue;
    const ranged = line.match(
      /^(\d+)\s*[–-]\s*(\d+)\s*min\s*·\s*Página\s+(\d+):\s*(.*)$/i,
    );
    if (ranged) {
      slots.push({
        page: Number(ranged[3]),
        start: Number(ranged[1]),
        end: Number(ranged[2]),
        summary: ranged[4],
      });
      cursor = Number(ranged[2]);
      continue;
    }
    const timed = line.match(/^Página\s+(\d+)\s*\((\d+)\s*min\):\s*(.*)$/i);
    if (timed) {
      const duration = Number(timed[2]);
      slots.push({
        page: Number(timed[1]),
        start: cursor,
        end: cursor + duration,
        summary: timed[3],
      });
      cursor += duration;
      continue;
    }
    notes.push(line);
  }
  return { slots, notes };
}

/** Uma faixa por página; sem roteiro cronometrado, divide a aula em partes iguais. */
export function slotsFor(
  plan: JudgeSynthesisOutput,
  durationMinutes: number,
): PlanSlot[] {
  const pages = [...plan.page_by_page_plan].sort(
    (a, b) => a.page_index - b.page_index,
  );
  const parsed = parseTimeline(plan.consolidated_lesson_plan).slots;
  const byPage = new Map(parsed.map((slot) => [slot.page, slot]));
  if (pages.length && pages.every((page) => byPage.has(page.page_index))) {
    return pages.map((page) => byPage.get(page.page_index) as PlanSlot);
  }
  const step = pages.length ? durationMinutes / pages.length : 0;
  return pages.map((page, index) => ({
    page: page.page_index,
    start: Math.round(index * step),
    end: Math.round((index + 1) * step),
    summary: page.adapted_plan_for_page,
  }));
}

export interface RejectedIdea {
  where: string | null;
  idea: string;
  reason: string | null;
  instead: string | null;
}

/** Separa "Página 3 · ideia: vetado por REGRA (motivo). No lugar: alternativa." */
export function parseRejected(text: string): RejectedIdea {
  const match = text.match(
    /^(Páginas?\s+[\d, ]*\d)\s*·\s*(.+?): vetado por [A-Z0-9_]+ \((.+?)\)\.(?: No lugar: (.+?)\.?)?$/,
  );
  if (!match) return { where: null, idea: text, reason: null, instead: null };
  return {
    where: match[1],
    idea: match[2],
    reason: match[3],
    instead: match[4] ?? null,
  };
}
