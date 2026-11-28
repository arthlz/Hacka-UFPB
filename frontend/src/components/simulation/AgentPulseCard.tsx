"use client";

import {
  AlertTriangle,
  CheckCircle2,
  Circle,
  Loader2,
} from "lucide-react";

import { cn } from "../../lib/cn";

type Status = "idle" | "running" | "done" | "failed";

const TONES: Record<Status, string> = {
  idle: "border-slate-200 bg-slate-50 text-slate-700",
  running: "border-indigo-200 bg-indigo-50 text-indigo-950",
  done: "border-emerald-200 bg-emerald-50 text-emerald-950",
  failed: "border-amber-300 bg-amber-50 text-amber-950",
};

const LABELS: Record<Status, string> = {
  idle: "Aguardando",
  running: "Analisando…",
  done: "Concluiu",
  failed: "Não participou desta simulação",
};

export function AgentPulseCard({
  name,
  subtitle,
  status,
  latencyMs,
}: {
  name: string;
  subtitle?: string;
  status: Status;
  latencyMs?: number;
}) {
  const Icon =
    status === "running"
      ? Loader2
      : status === "done"
        ? CheckCircle2
        : status === "failed"
          ? AlertTriangle
          : Circle;

  return (
    <div
      className={cn(
        "rounded-card border p-3 transition-colors",
        TONES[status],
      )}
    >
      <div className="flex items-start gap-2">
        <Icon
          aria-hidden="true"
          className={cn(
            "mt-0.5 h-4 w-4 shrink-0",
            status === "running" ? "animate-spin" : "",
          )}
        />
        <div className="min-w-0">
          <p className="truncate text-sm font-semibold">{name}</p>
          {subtitle ? (
            <p className="truncate text-xs opacity-80">{subtitle}</p>
          ) : null}
          <p className="mt-1 text-xs font-medium">{LABELS[status]}</p>
          {latencyMs !== undefined ? (
            <p className="mt-1 text-xs tabular-nums opacity-80">
              {Math.round(latencyMs)} ms
            </p>
          ) : null}
        </div>
      </div>
    </div>
  );
}
