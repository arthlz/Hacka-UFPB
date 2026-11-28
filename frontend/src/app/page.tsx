"use client";

import type { ReactNode } from "react";
import { useEffect, useState } from "react";

import { AppHeader } from "../components/AppHeader";
import { ContextConfigurator } from "../components/classroom/ContextConfigurator";
import { ResultSection } from "../components/simulation/ResultSection";
import { SimulationSection } from "../components/simulation/SimulationSection";
import { StudentRoster } from "../components/students/StudentRoster";
import { ToastProvider } from "../components/ui/Toast";
import { ApiRequestError, switchContext } from "../lib/api";
import { useSimulationStream } from "../lib/useSimulationStream";
import { useWorkspace } from "../lib/workspace";

function Block({
  id,
  step,
  title,
  description,
  children,
}: {
  id: string;
  step: string;
  title: string;
  description: string;
  children?: ReactNode;
}) {
  const headingId = `${id}-title`;
  return (
    <section
      id={id}
      aria-labelledby={headingId}
      className="scroll-mt-6 border-t border-slate-200 pt-8 first:border-t-0 first:pt-0"
    >
      <div className="flex flex-wrap items-start gap-3">
        <span
          aria-hidden="true"
          className="inline-flex h-9 w-9 shrink-0 items-center justify-center rounded-badge bg-indigo-700 text-sm font-bold text-white"
        >
          {step}
        </span>
        <div>
          <h2 id={headingId} className="text-xl">
            {title}
          </h2>
          <p className="muted mt-1 max-w-3xl">{description}</p>
        </div>
      </div>
      <div className="mt-4">{children}</div>
    </section>
  );
}

export default function Home() {
  const { state, actions, hydrated } = useWorkspace();
  const stream = useSimulationStream(state.simulationId);
  const [switching, setSwitching] = useState<"full" | "judge_only" | null>(
    null,
  );
  const [switchError, setSwitchError] = useState<string | null>(null);
  const [lastMode, setLastMode] = useState<"full" | "judge_only" | null>(null);
  const staleResult = Boolean(
    state.resultFingerprint &&
      state.classroomFingerprint &&
      state.resultFingerprint !== state.classroomFingerprint,
  );

  useEffect(() => {
    setLastMode(null);
    setSwitchError(null);
  }, [state.classroomId]);

  useEffect(() => {
    const simulation = stream.state.simulation;
    if (stream.state.status === "COMPLETED" && simulation?.judge_output) {
      actions.setResultFingerprint(simulation.judge_output.context_fingerprint);
      actions.setTab("blockers");
    }
  }, [actions, stream.state.simulation, stream.state.status]);

  const handleSwitch = async (mode: "full" | "judge_only") => {
    if (!state.simulationId || !state.classroomId) return;
    setSwitching(mode);
    setSwitchError(null);
    try {
      const accepted = await switchContext({
        base_simulation_id: state.simulationId,
        target_classroom_id: state.classroomId,
        mode,
      });
      setLastMode(mode);
      actions.setSimulation(accepted.simulation_id);
    } catch (error) {
      setSwitchError(
        error instanceof ApiRequestError
          ? error.message
          : "Não foi possível reavaliar para a nova sala.",
      );
    } finally {
      setSwitching(null);
    }
  };

  return (
    <ToastProvider>
      <AppHeader />
      <div className="mx-auto max-w-6xl space-y-10 px-4 py-8 sm:px-6">
        <div className="surface border-indigo-200 bg-indigo-50/60">
          <p className="eyebrow">Jornada única</p>
          <p className="mt-2 text-sm text-slate-700">
            Quatro atos, sem menus: escolha a sala, importe a prova do aluno,
            suba a aula e compare o plano. O estado de sala e aula fica na URL.
          </p>
          <p className="mt-2 text-xs font-semibold text-indigo-900" aria-live="polite">
            {hydrated
              ? `Sala: ${state.classroomId ?? "não escolhida"} · Aula: ${
                  state.lessonId ?? "não escolhida"
                } · Alunos: ${state.studentIds.length}`
              : "Restaurando o estado da jornada…"}
          </p>
        </div>

        <Block
          id="contexto"
          step="A"
          title="Contexto da sala"
          description="Escolha entre a escola sem recursos e a escola equipada. As constraints ativas aparecem antes de qualquer IA."
        >
          <ContextConfigurator
            classroomId={state.classroomId}
            onSelect={actions.setClassroom}
            onFingerprint={actions.setClassroomFingerprint}
          />
          {staleResult ? (
            <p
              className="mt-4 rounded-card border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-950"
              role="status"
            >
              O resultado atual foi gerado para outra configuração de sala. No
              Bloco D você poderá reavaliar reaproveitando o roleplay ou rodar
              tudo de novo.
            </p>
          ) : null}
        </Block>

        <Block
          id="alunos"
          step="B"
          title="Gêmeo digital e Privacy Gate"
          description="A prova do aluno vira um diff de privacidade e um mapa de lacunas antes de qualquer chamada externa."
        >
          <StudentRoster
            classroomId={state.classroomId}
            selectedIds={state.studentIds}
            onToggle={actions.toggleStudent}
            onSelectMany={actions.setStudents}
            onSaved={() => undefined}
          />
        </Block>

        <Block
          id="aula"
          step="C"
          title="Aula e execução"
          description="Suba o material, dispare o túnel de vento e acompanhe os quatro estágios por SSE real."
        >
          <SimulationSection
            classroomId={state.classroomId}
            lessonId={state.lessonId}
            studentIds={state.studentIds}
            simulationId={state.simulationId}
            stream={stream}
            onLesson={actions.setLesson}
            onSimulation={actions.setSimulation}
          />
        </Block>

        <Block
          id="resultado"
          step="D"
          title="Resultado acionável"
          description="Mapa de bloqueios slide a slide, plano consolidado e PEI vivo — com comparação entre cenários."
        >
          <ResultSection
            simulation={stream.state.simulation}
            status={stream.state.status}
            activeTab={state.activeTab}
            onTab={actions.setTab}
            stale={staleResult}
            lastMode={lastMode}
            switching={switching}
            switchError={switchError}
            targetName={state.classroomId ?? undefined}
            onSwitch={(mode) => void handleSwitch(mode)}
          />
        </Block>
      </div>
    </ToastProvider>
  );
}
