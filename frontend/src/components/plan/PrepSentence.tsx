"use client";

import type { ReactNode } from "react";

import { cn } from "../../lib/cn";

export type PrepPanel = "sala" | "alunos" | "aula";

/**
 * Um trecho editável da frase de preparação. É um link para o painel que ele
 * abre: quebra de linha como texto e continua funcionando como âncora.
 */
export function PrepChunk({
  panel,
  active,
  missing = false,
  onToggle,
  children,
}: {
  panel: PrepPanel;
  active: boolean;
  /** Falta preencher: o trecho aparece grifado de marca-texto. */
  missing?: boolean;
  onToggle: (panel: PrepPanel) => void;
  children: ReactNode;
}) {
  return (
    <a
      href={`#painel-${panel}`}
      role="button"
      aria-expanded={active}
      aria-controls={`painel-${panel}`}
      onClick={(event) => {
        event.preventDefault();
        onToggle(panel);
      }}
      onKeyDown={(event) => {
        if (event.key === " ") {
          event.preventDefault();
          onToggle(panel);
        }
      }}
      className={cn(
        "cursor-pointer rounded-sm font-bold text-ink underline decoration-2 underline-offset-[0.2em] transition-colors print:no-underline",
        missing
          ? "bg-hi decoration-ink hover:decoration-board"
          : "decoration-board hover:bg-board-tint",
        active && !missing && "bg-board-tint",
      )}
    >
      {children}
    </a>
  );
}

/** A preparação da aula escrita como uma frase; cada trecho abre o próprio editor. */
export function PrepSentence({ children }: { children: ReactNode }) {
  return (
    <p className="max-w-4xl text-lg leading-relaxed sm:text-xl sm:leading-relaxed">
      {children}
    </p>
  );
}
