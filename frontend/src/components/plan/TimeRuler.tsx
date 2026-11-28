"use client";

import type { CSSProperties } from "react";

import { cn } from "../../lib/cn";

export interface RulerSlot {
  page: number;
  start: number;
  end: number;
  /** Quantos alunos acompanhados travam nesta página. */
  stuck: number;
  title?: string;
}

function describe(slot: RulerSlot): string {
  const who =
    slot.stuck === 0
      ? "ninguém trava"
      : slot.stuck === 1
        ? "1 aluno trava"
        : `${slot.stuck} alunos travam`;
  return `Página ${slot.page}${slot.title ? `, ${slot.title}` : ""}, dos ${slot.start} aos ${slot.end} minutos, ${who}`;
}

/**
 * A aula como régua de minutos: cada faixa é uma página, na largura do tempo
 * que ela ocupa, e cada risco vermelho é um aluno que trava ali.
 */
export function TimeRuler({
  slots,
  label,
  selected,
  onSelect,
  hrefFor,
  tone = "light",
}: {
  slots: RulerSlot[];
  label: string;
  selected?: number | null;
  onSelect?: (page: number) => void;
  hrefFor?: (page: number) => string;
  tone?: "light" | "plain";
}) {
  if (!slots.length) return null;
  const first = slots[0].start;
  const total = Math.max(slots[slots.length - 1].end - first, 1);
  let order = 0;

  return (
    <nav aria-label={label} className="select-none">
      <ol className="flex items-stretch">
        {slots.map((slot) => {
          const active = selected === slot.page;
          const marks = Array.from({ length: slot.stuck }, () => order++);
          const body = (
            <>
              <span
                aria-hidden="true"
                className="flex h-7 items-end justify-center gap-[3px] pb-1 sm:gap-1"
              >
                {marks.map((index) => (
                  <span
                    key={index}
                    className="mark-land block h-5 w-[3px] rotate-[16deg] rounded-full bg-mark sm:w-1"
                    style={{ "--mark-order": index } as CSSProperties}
                  />
                ))}
              </span>
              <span
                className={cn(
                  "flex h-14 items-center justify-center border-l-2 border-t-2 border-ink font-display text-xl font-bold transition-colors",
                  active
                    ? "bg-board text-white"
                    : tone === "plain"
                      ? "bg-paper text-ink group-hover:bg-board-tint"
                      : "bg-sheet text-ink group-hover:bg-board-tint",
                )}
              >
                <span aria-hidden="true">{slot.page}</span>
                <span className="sr-only">{describe(slot)}</span>
              </span>
            </>
          );
          const className =
            "group block w-full cursor-pointer text-left no-underline";
          return (
            <li
              key={slot.page}
              className="min-w-0 last:[&_.border-l-2]:border-r-2"
              style={{ flexGrow: slot.end - slot.start, flexBasis: 0 }}
            >
              {hrefFor ? (
                <a href={hrefFor(slot.page)} className={className}>
                  {body}
                </a>
              ) : (
                <button
                  type="button"
                  aria-pressed={active}
                  onClick={() => onSelect?.(slot.page)}
                  className={className}
                >
                  {body}
                </button>
              )}
            </li>
          );
        })}
      </ol>
      <div aria-hidden="true" className="relative mt-1 h-5 text-xs text-ink-soft">
        {slots.map((slot, index) => {
          // Rótulos de faixas curtas se sobrepõem. O rótulo final ("50 min") é
          // mais largo: a última faixa curta cede o lugar em qualquer largura.
          const lastShort =
            index === slots.length - 1 && (slot.end - slot.start) / total < 0.2;
          const crowded =
            index > 0 && (slot.start - slots[index - 1].start) / total < 0.14;
          return (
            <span
              key={slot.page}
              className={cn(
                "absolute top-0 tabular-nums",
                lastShort ? "hidden" : crowded && "hidden sm:inline",
              )}
              style={{ left: `${((slot.start - first) / total) * 100}%` }}
            >
              {slot.start}
            </span>
          );
        })}
        <span className="absolute right-0 top-0 tabular-nums">
          {slots[slots.length - 1].end} min
        </span>
      </div>
    </nav>
  );
}
