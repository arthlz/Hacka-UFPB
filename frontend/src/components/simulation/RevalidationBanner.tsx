"use client";

import { Loader2, RefreshCw, Zap } from "lucide-react";

import { Button } from "../ui/Button";

/** Aviso de que a sala mudou depois do teste, com as duas formas de refazer o plano. */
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
  if (!stale && !reusedParallelFeedback && !lastMode && !switching && !error) {
    return null;
  }

  return (
    <div className="space-y-2 print:hidden">
      {stale ? (
        <div role="status" className="notice notice-warn">
          <p className="font-bold">
            Este plano foi feito para outra sala
            {targetName ? `. A sala agora é ${targetName}` : ""}.
          </p>
          <p className="mt-1">
            Ajustar o plano é mais rápido: aproveita o que os alunos já disseram e
            só troca o que depende da sala. Testar do zero faz todos lerem a aula
            de novo.
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            <Button
              size="sm"
              onClick={() => onSwitch("judge_only")}
              disabled={Boolean(switching)}
              isLoading={switching === "judge_only"}
              icon={<Zap aria-hidden="true" className="h-4 w-4" />}
            >
              Ajustar o plano à nova sala
            </Button>
            <Button
              size="sm"
              variant="secondary"
              onClick={() => onSwitch("full")}
              disabled={Boolean(switching)}
              isLoading={switching === "full"}
              icon={<RefreshCw aria-hidden="true" className="h-4 w-4" />}
            >
              Testar do zero na nova sala
            </Button>
          </div>
        </div>
      ) : reusedParallelFeedback ? (
        <p role="status" className="notice border-pen-line bg-pen-tint text-ink">
          Plano ajustado à nova sala. As falas dos alunos são as do teste anterior;
          só mudou o que depende da sala.
        </p>
      ) : lastMode === "full" ? (
        <p role="status" className="notice border-pen-line bg-pen-tint text-ink">
          Teste refeito do zero para a sala atual.
        </p>
      ) : null}

      {switching ? (
        <p className="flex items-center gap-2 text-sm" role="status">
          <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" />
          Refazendo o plano para a nova sala…
        </p>
      ) : null}

      {error ? (
        <p role="alert" className="notice notice-error">
          {error}
        </p>
      ) : null}
    </div>
  );
}
