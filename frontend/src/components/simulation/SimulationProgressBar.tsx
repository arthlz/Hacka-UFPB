"use client";

import {
  AlertTriangle,
  CheckCircle2,
  Clock3,
  Loader2,
  RotateCcw,
  ShieldCheck,
  UsersRound,
} from "lucide-react";

import type { SimulationStreamState } from "../../lib/useSimulationStream";
import type { StudentProfile } from "../../types/domain";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";
import { AgentPulseCard } from "./AgentPulseCard";

const TERMINAL = new Set(["COMPLETED", "FAILED", "CANCELLED"]);

type StageStatus = "pending" | "running" | "done" | "failed";

const STAGE_META = [
  {
    title: "Privacy Gate Local",
    description: "Texto e prova já pseudonimizados antes da IA.",
    Icon: ShieldCheck,
  },
  {
    title: "Roleplay paralelo",
    description: "Agente Turma e alunos vivem a aula em paralelo.",
    Icon: UsersRound,
  },
  {
    title: "Juiz & Constraints",
    description: "O plano é validado contra os recursos reais da sala.",
    Icon: AlertTriangle,
  },
  {
    title: "Plano acionável pronto",
    description: "Slide a slide, com critério de sucesso e plano B.",
    Icon: CheckCircle2,
  },
];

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
  const running = Boolean(status && !TERMINAL.has(status));
  const failedAgents = new Set(state.simulation?.failed_agents ?? []);
  const partialFailure = state.simulation?.failed_agents.length
    ? state.simulation.failed_agents
    : [];
  const telemetry = state.simulation?.telemetry;
  const roleplayFallback = current >= 2 ? ("done" as const) : ("running" as const);

  const agentStatus = (key: string, fallback: "running" | "done") => {
    const progress = state.agents[key];
    if (failedAgents.has(key)) return "failed" as const;
    if (progress?.status) return progress.status;
    if (status === "COMPLETED") return "done" as const;
    return fallback;
  };

  return (
    <div className="space-y-5">
      <div>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-base">Progresso da simulação</h3>
          <div className="flex items-center gap-2" aria-live="polite">
            <Badge tone={status === "FAILED" ? "danger" : running ? "info" : "neutral"}>
              {status ?? "Aguardando"}
            </Badge>
            <span className="text-sm font-semibold tabular-nums text-slate-800">
              {state.progress}%
            </span>
          </div>
        </div>
        <div
          className="mt-2 h-2 overflow-hidden rounded-badge bg-slate-200"
          role="progressbar"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={state.progress}
          aria-valuetext={`${state.progress}% — ${status ?? "aguardando"}`}
        >
          <div
            className="h-full bg-indigo-600 transition-[width] duration-500"
            style={{ width: `${state.progress}%` }}
          />
        </div>
        {state.events.length ? (
          <p className="muted mt-2" aria-live="polite">
            {state.events[state.events.length - 1]?.message}
          </p>
        ) : null}
      </div>

      <ol className="space-y-2">
        {STAGE_META.map((stage, index) => {
          const stageState = stageStatus(index, current, status);
          const Icon = stage.Icon;
          const latency =
            index === 0
              ? telemetry?.anonymization_ms
              : index === 1
                ? telemetry?.parallel_roleplay_ms
                : index === 2
                  ? telemetry?.judge_ms
                  : undefined;
          return (
            <li
              key={stage.title}
              className="flex items-start gap-3 rounded-card border border-slate-200 bg-white p-3"
            >
              <span className="mt-0.5">
                {stageState === "done" ? (
                  <CheckCircle2 aria-hidden="true" className="h-5 w-5 text-emerald-700" />
                ) : stageState === "running" ? (
                  <Loader2 aria-hidden="true" className="h-5 w-5 animate-spin text-indigo-700" />
                ) : stageState === "failed" ? (
                  <AlertTriangle aria-hidden="true" className="h-5 w-5 text-red-700" />
                ) : (
                  <Icon aria-hidden="true" className="h-5 w-5 text-slate-400" />
                )}
              </span>
              <div className="flex-1">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="text-sm font-semibold text-slate-900">{stage.title}</p>
                  {latency !== undefined && latency > 0 ? (
                    <span className="flex items-center gap-1 text-xs tabular-nums text-slate-600">
                      <Clock3 aria-hidden="true" className="h-3.5 w-3.5" />
                      {Math.round(latency)} ms
                    </span>
                  ) : null}
                </div>
                <p className="muted mt-0.5">{stage.description}</p>
              </div>
            </li>
          );
        })}
      </ol>

      {current >= 1 || status === "COMPLETED" ? (
        <div>
          <h4 className="text-sm font-semibold text-slate-900">Agentes do roleplay</h4>
          <div className="mt-2 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            <AgentPulseCard
              name="Agente Turma"
              subtitle="Ritmo coletivo e riscos de tempo"
              status={agentStatus("class", roleplayFallback)}
              latencyMs={state.agents.class?.latencyMs}
            />
            {students.map((student) => {
              const key = `student:${student.id}`;
              return (
                <AgentPulseCard
                  key={key}
                  name={student.pseudonym}
                  subtitle={student.cognitive_profile}
                  status={agentStatus(key, roleplayFallback)}
                  latencyMs={state.agents[key]?.latencyMs}
                />
              );
            })}
          </div>
          {partialFailure.length ? (
            <p
              className="mt-2 rounded-card border border-amber-200 bg-amber-50 px-3 py-2 text-sm text-amber-950"
              role="status"
            >
              Falha parcial tolerada: {partialFailure.length} agente(s) não
              participaram. O plano segue com os demais.
            </p>
          ) : null}
        </div>
      ) : null}

      {status === "FAILED" ? (
        <div
          role="alert"
          className="space-y-3 rounded-card border border-red-200 bg-red-50 p-4 text-sm text-red-950"
        >
          <p className="font-semibold">
            {state.error?.message ?? "A simulação falhou antes do plano."}
          </p>
          <p>
            Você pode tentar de novo ou usar a aula de exemplo para não travar a
            demonstração.
          </p>
          <div className="flex flex-wrap gap-2">
            <Button
              size="sm"
              onClick={onRetry}
              icon={<RotateCcw aria-hidden="true" className="h-4 w-4" />}
            >
              Tentar de novo
            </Button>
            <Button size="sm" variant="secondary" onClick={onUseExample}>
              Usar aula exemplo
            </Button>
          </div>
        </div>
      ) : null}

      {status === "CANCELLED" ? (
        <div
          role="status"
          className="rounded-card border border-slate-300 bg-slate-50 p-3 text-sm text-slate-800"
        >
          Simulação cancelada. Ajuste a sala ou a aula e dispare novamente.
        </div>
      ) : null}

      {status === "COMPLETED" && telemetry ? (
        <p className="flex flex-wrap items-center gap-2 text-xs text-slate-600">
          <Clock3 aria-hidden="true" className="h-3.5 w-3.5" />
          Tempo total {Math.round(telemetry.total_latency_ms)} ms · Roleplay{" "}
          {Math.round(telemetry.parallel_roleplay_ms)} ms · Custo US${" "}
          {telemetry.estimated_cost_usd.toFixed(4)} · Modo {telemetry.provider}
        </p>
      ) : null}
    </div>
  );
}
