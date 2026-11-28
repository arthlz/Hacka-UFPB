"use client";

import { AArrowUp } from "lucide-react";
import { useEffect, useState } from "react";

import { cn } from "../lib/cn";

const KEY = "simulador.leitura";

/** Letra e espaçamento maiores em todo o site (Spec 04, §7). */
export function ReadingToggle({ className }: { className?: string }) {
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
        "inline-flex min-h-10 items-center gap-1.5 rounded-control border px-3 text-sm font-bold transition-colors print:hidden",
        comfortable
          ? "border-board bg-board-tint text-board"
          : "border-line-strong bg-sheet text-ink hover:border-board",
        className,
      )}
    >
      <AArrowUp aria-hidden="true" className="h-5 w-5" />
      Letra maior
    </button>
  );
}
