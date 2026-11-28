"use client";

import { AlertTriangle, Check, Loader2, RotateCcw } from "lucide-react";

import { cn } from "../../lib/cn";
import { studentName } from "../../lib/labels";
import type { SimulationStreamState } from "../../lib/useSimulationStream";
import type { StudentProfile } from "../../types/domain";
import { Button } from "../ui/Button";
import { AgentPulseCard } from "./AgentPulseCard";

type StageStatus = "pending" | "running" | "done" | "failed";

// A ordem é a do teste: cada etapa só começa quando a anterior termina.
const STAGES = [
  "Nomes e documentos retirados",
  "Alunos e turma leem a aula",
  "Plano conferido com a sala",
  "Plano pronto",
];

const HEADLINES: Record<string, string> = {
  CREATED: "Preparando o teste",
  ANONYMIZING: "Retirando nomes e documentos",
  SIMULATING_PARALLEL: "Os alunos estão lendo a aula",
  JUDGING_CONSTRAINTS: "Conferindo o plano com o que a sala tem",
  COMPLETED: "Plano pronto",
  FAILED: "O teste parou antes de chegar ao plano",
  CANCELLED: "Teste cancelado",
};

function stageOf(status: SimulationStreamState["status"]): number {
  if (status === "ANONYMIZING") return 0;
  if (status === "SIMULATING_PARALLEL") return 1;
  if (status === "JUDGING_CONSTRAINTS") return 2;
  if (status === "COMPLETED") return 4;
  if (status === "FAILED") return 2;
  return -1;
}

function stageStatus(
  index: number,
  current: number,
  status: SimulationStreamState["status"],
): StageStatus {
  if (status === "COMPLETED") return "done";
  if (status === "FAILED") {
    if (index < Math.max(current, 0)) return "done";
    return index === Math.max(current, 0) ? "failed" : "pending";
  }
  if (current < 0) return "pending";
  if (index < current) return "done";
  if (index === current) return "running";
  return "pending";
}

/** O teste em andamento, com os eventos reais do servidor: quem já leu, em que etapa está. */
export function SimulationProgressBar({
  state,
  students,
  onRetry,
  onUseExample,
}: {
  state: SimulationStreamState;
  students: StudentProfile[];
  onRetry: () => void;
  onUseExample: () => void;
}) {
  const status = state.status;
  const current = stageOf(status);
  const failedAgents = new Set(state.simulation?.failed_agents ?? []);
  const roleplayFallback = current >= 2 ? ("done" as const) : ("running" as const);

  const agentStatus = (key: string) => {
    const progress = state.agents[key];
    if (failedAgents.has(key)) return "failed" as const;
    if (progress?.status) return progress.status;
    if (status === "COMPLETED") return "done" as const;
    if (current < 1) return "idle" as const;
    return roleplayFallback;
  };

  return (
    <section aria-labelledby="teste-titulo" className="space-y-6">
      <div>
        <h2 id="teste-titulo" className="text-2xl" aria-live="polite">
          {HEADLINES[status ?? "CREATED"] ?? "Preparando o teste"}
        </h2>
        {status !== "FAILED" && status !== "CANCELLED" ? (
          <div className="mt-4 flex items-center gap-3">
            <div
              className="h-3 flex-1 overflow-hidden rounded-badge bg-line"
              role="progressbar"
              aria-label="Andamento do teste"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={state.progress}
            >
              <div
                className="h-full bg-board transition-[width] duration-500"
                style={{ width: `${state.progress}%` }}
              />
            </div>
            <span className="w-12 text-right text-sm font-bold tabular-nums">
              {state.progress}%
            </span>
          </div>
        ) : null}
      </div>

      <ol className="grid gap-x-6 gap-y-2 sm:grid-cols-2 lg:grid-cols-4" aria-label="Etapas do teste">
        {STAGES.map((label, index) => {
          const stage = stageStatus(index, current, status);
          return (
            <li
              key={label}
              aria-current={stage === "running" ? "step" : undefined}
              className={cn(
                "flex items-start gap-2 border-t-2 pt-2 text-sm",
                stage === "done" && "border-board text-ink",
                stage === "running" && "border-pen font-bold text-ink",
                stage === "failed" && "border-mark font-bold text-mark-deep",
                stage === "pending" && "border-line text-ink-soft",
              )}
            >
              <span aria-hidden="true" className="mt-0.5 flex h-4 w-4 shrink-0 items-center justify-center">
                {stage === "done" ? (
                  <Check className="h-4 w-4 text-board" strokeWidth={3} />
                ) : stage === "running" ? (
                  <Loader2 className="h-4 w-4 animate-spin text-pen" />
                ) : stage === "failed" ? (
                  <AlertTriangle className="h-4 w-4" />
                ) : null}
              </span>
              <span>
                {index + 1}. {label}
                <span className="sr-only">
                  {stage === "done"
                    ? " (concluída)"
                    : stage === "running"
                      ? " (em andamento)"
                      : stage === "failed"
                        ? " (parou aqui)"
                        : " (ainda não começou)"}
                </span>
              </span>
            </li>
          );
        })}
      </ol>

      {status !== "CANCELLED" ? (
        <div>
          <h3 className="text-base">Quem está lendo</h3>
          <ul className="mt-1 max-w-2xl divide-y divide-line">
            <AgentPulseCard
              name="Turma toda"
              subtitle="ritmo coletivo e tempo de aula"
              status={agentStatus("class")}
            />
            {students.map((student) => (
              <AgentPulseCard
                key={student.id}
                name={studentName(student.pseudonym)}
                subtitle={student.cognitive_profile}
                status={agentStatus(`student:${student.id}`)}
              />
            ))}
          </ul>
        </div>
      ) : null}

      {status === "FAILED" ? (
        <div role="alert" className="notice notice-error space-y-3">
          <p className="font-bold">
            {state.error?.message ?? "O teste parou antes de chegar ao plano."}
          </p>
          <p>Sua sala, seus alunos e o material continuam salvos.</p>
          <div className="flex flex-wrap gap-2">
            <Button
              size="sm"
              onClick={onRetry}
              icon={<RotateCcw aria-hidden="true" className="h-4 w-4" />}
            >
              Testar de novo
            </Button>
            <Button size="sm" variant="secondary" onClick={onUseExample}>
              Usar a aula de exemplo
            </Button>
          </div>
        </div>
      ) : null}

      {status === "CANCELLED" ? (
        <p role="status" className="notice border-line bg-sheet">
          Nada foi alterado. Ajuste a sala ou o material e teste de novo quando
          quiser.
        </p>
      ) : null}
    </section>
  );
}
