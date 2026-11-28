"use client";

import { AlertTriangle, Check, Loader2 } from "lucide-react";

import { cn } from "../../lib/cn";

type Status = "idle" | "running" | "done" | "failed";

const LABELS: Record<Status, string> = {
  idle: "Aguardando",
  running: "Lendo a aula…",
  done: "Terminou de ler",
  failed: "Não conseguiu participar deste teste",
};

/** Um leitor do teste (a turma ou um aluno) e em que ponto ele está. */
export function AgentPulseCard({
  name,
  subtitle,
  status,
}: {
  name: string;
  subtitle?: string;
  status: Status;
}) {
  return (
    <li className="flex items-center gap-3 py-2.5">
      <span
        aria-hidden="true"
        className={cn(
          "flex h-7 w-7 shrink-0 items-center justify-center rounded-badge border-2",
          status === "done" && "border-board bg-board text-white",
          status === "running" && "border-pen text-pen",
          status === "failed" && "border-hi-line bg-hi-tint text-hi-deep",
          status === "idle" && "border-line-strong text-ink-faint",
        )}
      >
        {status === "done" ? (
          <Check className="h-4 w-4" strokeWidth={3} />
        ) : status === "running" ? (
          <Loader2 className="h-4 w-4 animate-spin" />
        ) : status === "failed" ? (
          <AlertTriangle className="h-4 w-4" />
        ) : null}
      </span>
      <span className="min-w-0 flex-1">
        <span className="font-bold">{name}</span>
        {subtitle ? <span className="text-ink-soft">, {subtitle}</span> : null}
      </span>
      <span
        className={cn(
          "shrink-0 text-sm",
          status === "failed" ? "font-bold text-hi-deep" : "text-ink-soft",
        )}
      >
        {LABELS[status]}
      </span>
    </li>
  );
}
