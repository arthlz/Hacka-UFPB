"use client";

import { AArrowUp } from "lucide-react";
import { useEffect, useState } from "react";

import { cn } from "../lib/cn";

const KEY = "simulador.leitura";

/** Letra e espaçamento maiores em todo o site (Spec 04, §7). */
export function ReadingToggle({
  className,
  compact = false,
}: {
  className?: string;
  /** No cabeçalho do site o rótulo some em tela estreita; o nome fica para o leitor de tela. */
  compact?: boolean;
}) {
  const [comfortable, setComfortable] = useState(false);

  useEffect(() => {
    try {
      setComfortable(window.localStorage.getItem(KEY) === "comfortable");
    } catch {
      // sem armazenamento, a preferência vale só para esta visita
    }
  }, []);

  useEffect(() => {
    if (comfortable) document.documentElement.dataset.reading = "comfortable";
    else delete document.documentElement.dataset.reading;
  }, [comfortable]);

  return (
    <button
      type="button"
      aria-pressed={comfortable}
      onClick={() => {
        const next = !comfortable;
        setComfortable(next);
        try {
          window.localStorage.setItem(KEY, next ? "comfortable" : "default");
        } catch {
          // idem
        }
      }}
      className={cn(
        "btn inline-flex min-h-10 items-center gap-1.5 rounded-control px-2.5 text-sm font-medium print:hidden",
        comfortable
          ? "bg-board-tint text-board"
          : "text-ink-soft hover:bg-paper-dim hover:text-ink",
        className,
      )}
    >
      <AArrowUp aria-hidden="true" className="h-5 w-5" />
      <span className={compact ? "sr-only lg:not-sr-only" : undefined}>Letra maior</span>
    </button>
  );
}
