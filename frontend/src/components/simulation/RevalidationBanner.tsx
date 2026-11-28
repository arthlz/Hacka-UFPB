"use client";

import {
  AlertTriangle,
  Info,
  Loader2,
  RefreshCw,
  Zap,
} from "lucide-react";

import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";

export function RevalidationBanner({
  reusedParallelFeedback,
  stale,
  lastMode,
  switching,
  error,
  targetName,
  onSwitch,
}: {
  reusedParallelFeedback: boolean;
  stale: boolean;
  lastMode: "full" | "judge_only" | null;
  switching: "full" | "judge_only" | null;
  error: string | null;
  targetName?: string;
  onSwitch: (mode: "full" | "judge_only") => void;
}) {
  return (
    <div className="space-y-2">
      {stale ? (
        <div
          role="status"
          className="flex flex-wrap items-start justify-between gap-3 rounded-card border border-amber-300 bg-amber-50 p-4 text-sm text-amber-950"
        >
          <div className="flex items-start gap-2">
            <AlertTriangle aria-hidden="true" className="mt-0.5 h-5 w-5 shrink-0" />
            <div>
              <p className="font-semibold">
                A sala mudou desde este resultado
                {targetName ? `: ${targetName}` : ""}.
              </p>
              <p className="mt-1">
                Reavalie o mesmo material e os mesmos alunos para a nova
                configuração. A comparação é o ponto do pitch.
              </p>
            </div>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button
              size="sm"
              onClick={() => onSwitch("full")}
              disabled={Boolean(switching)}
              isLoading={switching === "full"}
              icon={<RefreshCw aria-hidden="true" className="h-4 w-4" />}
            >
              Reavaliar tudo (full)
            </Button>
            <Button
              size="sm"
              variant="secondary"
              onClick={() => onSwitch("judge_only")}
              disabled={Boolean(switching)}
              isLoading={switching === "judge_only"}
              icon={<Zap aria-hidden="true" className="h-4 w-4" />}
            >
              Reavaliação rápida (judge_only)
            </Button>
          </div>
        </div>
      ) : null}

      {reusedParallelFeedback ? (
        <div
          role="status"
          className="flex flex-wrap items-center gap-2 rounded-card border border-indigo-200 bg-indigo-50 p-3 text-sm text-indigo-950"
        >
          <Info aria-hidden="true" className="h-4 w-4" />
          <span>
            Reavaliação rápida: feedback dos alunos reaproveitado; plano
            revalidado para a nova sala.
          </span>
          <Badge tone="info">judge_only</Badge>
        </div>
      ) : lastMode === "full" ? (
        <div
          role="status"
          className="flex flex-wrap items-center gap-2 rounded-card border border-slate-200 bg-slate-50 p-3 text-sm text-slate-800"
        >
          <RefreshCw aria-hidden="true" className="h-4 w-4" />
          <span>
            Reavaliação completa: roleplay e Juiz rodaram de novo para a sala
            atual.
          </span>
          <Badge tone="neutral">full</Badge>
        </div>
      ) : null}

      {switching ? (
        <p className="flex items-center gap-2 text-sm text-slate-700" role="status">
          <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" />
          Reavaliando o plano…
        </p>
      ) : null}

      {error ? (
        <p
          role="alert"
          className="rounded-card border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-950"
        >
          {error}
        </p>
      ) : null}
    </div>
  );
}
