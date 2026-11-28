"use client";

import { Printer } from "lucide-react";

import type { SimulationRecord } from "../../lib/api";
import { resourceList, roomShortName, studentName, joinList } from "../../lib/labels";
import type { TeacherProfile } from "../../lib/teacher";
import type { WorkspaceTab } from "../../lib/workspace";
import { Button } from "../ui/Button";
import { Tabs, type TabItem } from "../ui/Tabs";
import { Bastidores } from "./Bastidores";
import { ConsolidatedPlanTab } from "./ConsolidatedPlanTab";
import { LivePeiDrawer } from "./LivePeiDrawer";
import { RevalidationBanner } from "./RevalidationBanner";
import { SlideComparisonView } from "./SlideComparisonView";

/** O plano: onde a aula trava, o roteiro por minuto e o PEI de cada aluno. */
export function ResultSection({
  simulation,
  activeTab,
  onTab,
  stale,
  lastMode,
  switching,
  switchError,
  targetName,
  teacher,
  showBastidores,
  onSwitch,
}: {
  simulation: SimulationRecord;
  activeTab: WorkspaceTab;
  onTab: (tab: WorkspaceTab) => void;
  stale: boolean;
  lastMode: "full" | "judge_only" | null;
  switching: "full" | "judge_only" | null;
  switchError: string | null;
  targetName?: string;
  teacher: TeacherProfile | null;
  showBastidores: boolean;
  onSwitch: (mode: "full" | "judge_only") => void;
}) {
  const plan = simulation.judge_output;
  if (!plan) {
    return (
      <p className="surface">
        Este teste terminou sem plano. Teste a aula de novo para gerar um.
      </p>
    );
  }

  const room = simulation.classroom;
  const pages = plan.page_by_page_plan;
  const blocked = pages.filter((page) => page.blocked_students.length > 0).length;
  const pace = simulation.parallel_feedback?.class?.estimated_pace_minutes;
  const titles = new Map(
    simulation.lesson.pages.map((page) => [page.page_index, page.title_guess]),
  );
  const absent = simulation.failed_agents.map((key) => {
    if (key === "class") return "a turma";
    const student = simulation.students.find((item) => `student:${item.id}` === key);
    return student ? studentName(student.pseudonym) : "um aluno";
  });

  const tabs: TabItem[] = [
    {
      id: "blockers",
      label: "Onde trava",
      content: <SlideComparisonView plan={plan} simulation={simulation} />,
    },
    {
      id: "plan",
      label: "Roteiro da aula",
      content: (
        <ConsolidatedPlanTab
          plan={plan}
          durationMinutes={room.duration_minutes}
          simulationId={simulation.id}
          titles={titles}
          bncc={simulation.parallel_feedback?.class?.bncc_alignment_notes}
        />
      ),
    },
    {
      id: "pei",
      label: "PEI de cada aluno",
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
    <section aria-labelledby="plano-titulo" className="space-y-6">
      <p className="hidden text-sm print:block">
        Plano de aula{teacher ? ` preparado por ${teacher.name}` : ""}
        {teacher?.school ? `, ${teacher.school}` : ""}. Material:{" "}
        {simulation.lesson.filename}.
      </p>
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 id="plano-titulo" className="max-w-3xl text-2xl">
            {blocked === 0
              ? "Nenhum aluno acompanhado trava nesta aula."
              : `Os alunos acompanhados travam em ${blocked} das ${pages.length} páginas.`}
          </h2>
          <p className="mt-2 max-w-3xl text-ink-soft">
            Plano para {roomShortName(room.name)}: {room.duration_minutes} min,{" "}
            {room.student_count} alunos, {resourceList(room.available_resources)}.
            {pace
              ? ` No ritmo da turma, o material como está levaria ${pace} min.`
              : ""}
          </p>
        </div>
        <Button
          variant="secondary"
          className="print:hidden"
          onClick={() => window.print()}
          icon={<Printer aria-hidden="true" className="h-4 w-4" />}
        >
          Imprimir esta aba
        </Button>
      </div>

      <RevalidationBanner
        reusedParallelFeedback={plan.reused_parallel_feedback}
        stale={stale}
        lastMode={lastMode}
        switching={switching}
        error={switchError}
        targetName={targetName}
        onSwitch={onSwitch}
      />

      {absent.length ? (
        <p role="status" className="notice notice-warn">
          {joinList(absent)} não {absent.length === 1 ? "conseguiu" : "conseguiram"}{" "}
          participar deste teste. O plano considera os demais; teste de novo para
          incluir todos.
        </p>
      ) : null}

      <Tabs
        items={tabs}
        value={activeTab}
        onChange={(value) => onTab(value as WorkspaceTab)}
        label="Partes do plano"
      />

      <p className="max-w-3xl text-sm text-ink-soft">{plan.disclaimer}</p>

      <Bastidores plan={plan} simulationId={simulation.id} defaultOpen={showBastidores} />
    </section>
  );
}
