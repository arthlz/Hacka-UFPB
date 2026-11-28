"use client";

import type { SimulationRecord } from "../../lib/api";
import type { WorkspaceTab } from "../../lib/workspace";
import type { SimulationStatus } from "../../types/domain";
import { Tabs, type TabItem } from "../ui/Tabs";
import { ConsolidatedPlanTab } from "./ConsolidatedPlanTab";
import { CostTelemetryBadge } from "./CostTelemetryBadge";
import { LivePeiDrawer } from "./LivePeiDrawer";
import { RevalidationBanner } from "./RevalidationBanner";
import { SlideComparisonView } from "./SlideComparisonView";

export function ResultSection({
  simulation,
  status,
  activeTab,
  onTab,
  stale,
  lastMode,
  switching,
  switchError,
  targetName,
  onSwitch,
}: {
  simulation: SimulationRecord | null;
  status: SimulationStatus | null;
  activeTab: WorkspaceTab;
  onTab: (tab: WorkspaceTab) => void;
  stale: boolean;
  lastMode: "full" | "judge_only" | null;
  switching: "full" | "judge_only" | null;
  switchError: string | null;
  targetName?: string;
  onSwitch: (mode: "full" | "judge_only") => void;
}) {
  if (!simulation) {
    if (status === "COMPLETED") {
      return (
        <p className="surface text-sm text-slate-800" aria-live="polite">
          Abrindo o plano consolidado…
        </p>
      );
    }
    if (status === "FAILED") {
      return (
        <p className="surface border-red-200 bg-red-50 text-sm text-red-950">
          A simulação falhou antes de produzir o plano. Use o Bloco C para tentar
          de novo ou carregar a aula de exemplo.
        </p>
      );
    }
    if (status === "CANCELLED") {
      return (
        <p className="surface text-sm text-slate-800">
          A simulação foi cancelada. Dispare novamente no Bloco C quando estiver
          pronto.
        </p>
      );
    }
    if (status) {
      return (
        <p className="surface text-sm text-slate-800" aria-live="polite">
          O plano acionável aparece aqui quando a simulação terminar.
        </p>
      );
    }
    return (
      <div className="surface">
        <p className="font-semibold text-slate-900">
          O resultado nasce da simulação.
        </p>
        <p className="muted mt-1">
          Escolha a sala, selecione ao menos um aluno, carregue a aula e dispare
          o túnel de vento no Bloco C.
        </p>
      </div>
    );
  }

  if (!simulation.judge_output) {
    return (
      <p className="surface text-sm text-slate-800">
        Esta simulação ainda não tem plano consolidado. Verifique o status no
        Bloco C.
      </p>
    );
  }

  const plan = simulation.judge_output;
  const tabs: TabItem[] = [
    {
      id: "blockers",
      label: "Mapa de bloqueios",
      content: (
        <SlideComparisonView
          plan={plan}
          feedback={simulation.parallel_feedback}
        />
      ),
    },
    {
      id: "plan",
      label: "Plano consolidado",
      content: (
        <ConsolidatedPlanTab
          plan={plan}
          durationMinutes={simulation.classroom.duration_minutes}
          simulationId={simulation.id}
        />
      ),
    },
    {
      id: "pei",
      label: "PEI vivo",
      content: (
        <LivePeiDrawer
          plan={plan}
          students={simulation.students}
          feedback={simulation.parallel_feedback}
        />
      ),
    },
  ];

  return (
    <div className="space-y-4">
      <RevalidationBanner
        reusedParallelFeedback={plan.reused_parallel_feedback}
        stale={stale}
        lastMode={lastMode}
        switching={switching}
        error={switchError}
        targetName={targetName}
        onSwitch={onSwitch}
      />
      {!stale && !lastMode ? (
        <p className="muted">
          Para comparar, troque para o Cenário B no Bloco A: o banner de
          reavaliação aparece aqui.
        </p>
      ) : null}
      <Tabs
        items={tabs}
        value={activeTab}
        onChange={(value) => onTab(value as WorkspaceTab)}
        label="Abas do resultado"
      />
      {plan.telemetry ? <CostTelemetryBadge telemetry={plan.telemetry} /> : null}
    </div>
  );
}
