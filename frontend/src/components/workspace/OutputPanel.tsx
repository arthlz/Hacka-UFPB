"use client";

import { Printer } from "lucide-react";
import { useState } from "react";

import type { SimulationRecord } from "../../lib/api";
import {
  DIFFICULTY_LABELS,
  joinList,
  resourceList,
  roomShortName,
  studentName,
} from "../../lib/labels";
import type { TeacherProfile } from "../../lib/teacher";
import { Bastidores } from "../simulation/Bastidores";
import { ConsolidatedPlanTab } from "../simulation/ConsolidatedPlanTab";
import { RevalidationBanner } from "../simulation/RevalidationBanner";
import { SlideComparisonView } from "../simulation/SlideComparisonView";
import { Button } from "../ui/Button";
import { Tabs, type TabItem } from "../ui/Tabs";
import { MaterialsPanel } from "./MaterialsPanel";
import { PostLessonPanel } from "./PostLessonPanel";

type OutputTab = "plano" | "parecer" | "materiais" | "posaula";

/** Saída do teste em três blocos: plano de aula, parecer da turma e materiais. */
export function OutputPanel({
  simulation,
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
  stale: boolean;
  lastMode: "full" | "judge_only" | null;
  switching: "full" | "judge_only" | null;
  switchError: string | null;
  targetName?: string;
  teacher: TeacherProfile | null;
  showBastidores: boolean;
  onSwitch: (mode: "full" | "judge_only") => void;
}) {
  const [tab, setTab] = useState<OutputTab>("plano");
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
  const feedback = simulation.parallel_feedback;
  const pace = feedback?.class?.estimated_pace_minutes;
  const titles = new Map(
    simulation.lesson.pages.map((page) => [page.page_index, page.title_guess]),
  );
  const absent = simulation.failed_agents.map((key) => {
    if (key === "class") return "a turma";
    const student = simulation.students.find((item) => `student:${item.id}` === key);
    return student ? studentName(student.pseudonym) : "um aluno";
  });
  // Gargalos sem página vão no resumo; os demais aparecem em cada página anotada.
  const general = (feedback?.class?.collective_bottlenecks ?? []).filter(
    (note) => !/^Página\s+\d+:/i.test(note),
  );

  const tabs: TabItem[] = [
    {
      id: "plano",
      label: "Plano de aula",
      content: (
        <ConsolidatedPlanTab
          plan={plan}
          durationMinutes={room.duration_minutes}
          simulationId={simulation.id}
          titles={titles}
          bncc={feedback?.class?.bncc_alignment_notes}
        />
      ),
    },
    {
      id: "parecer",
      label: "Parecer da turma",
      content: (
        <div className="space-y-8">
          <div className="grid gap-x-10 gap-y-6 lg:grid-cols-2">
            <section aria-labelledby="turma-ritmo">
              <h3 id="turma-ritmo" className="font-display text-xl font-bold">
                A turma toda
              </h3>
              <p className="mt-2">
                {pace
                  ? `No ritmo desta turma, o material como está levaria ${pace} min de uma aula de ${room.duration_minutes} min.`
                  : "O ritmo coletivo não foi estimado neste teste."}
              </p>
              {general.length ? (
                <ul className="mt-2 list-disc space-y-1 pl-5">
                  {general.map((note) => (
                    <li key={note}>{note}</li>
                  ))}
                </ul>
              ) : null}
            </section>
            <section aria-labelledby="turma-alunos">
              <h3 id="turma-alunos" className="font-display text-xl font-bold">
                Alunos acompanhados
              </h3>
              <ul className="mt-2 divide-y divide-line">
                {(feedback?.students ?? []).map((student) => {
                  const stuck = student.friction_points
                    .filter((point) => point.severity !== "OK")
                    .map((point) => point.page_index)
                    .sort((a, b) => a - b);
                  return (
                    <li key={student.student_id} className="py-2">
                      <strong>{studentName(student.pseudonym)}</strong>: dificuldade{" "}
                      {DIFFICULTY_LABELS[student.overall_risk]} nesta aula.{" "}
                      {stuck.length
                        ? `Encontra atrito ${stuck.length === 1 ? "na página" : "nas páginas"} ${joinList(stuck.map(String))}.`
                        : "Não encontra atrito em nenhuma página."}
                    </li>
                  );
                })}
              </ul>
            </section>
          </div>
          <SlideComparisonView plan={plan} simulation={simulation} />
        </div>
      ),
    },
    {
      id: "materiais",
      label: "Materiais",
      content: <MaterialsPanel simulation={simulation} />,
    },
    {
      id: "posaula",
      label: "Pós-aula",
      content: <PostLessonPanel simulation={simulation} />,
    },
  ];

  return (
    <section aria-labelledby="saida-titulo" className="space-y-6">
      <p className="hidden text-sm print:block">
        Plano de aula{teacher ? ` preparado por ${teacher.name}` : ""}
        {teacher?.school ? `, ${teacher.school}` : ""}. Material:{" "}
        {simulation.lesson.filename}.
      </p>
      <div className="flex flex-wrap items-start justify-between gap-4 border-t-2 border-ink pt-4">
        <div>
          <h2 id="saida-titulo" className="max-w-3xl text-2xl">
            {blocked === 0
              ? "Nenhum aluno acompanhado trava nesta aula."
              : `Os alunos acompanhados travam em ${blocked} das ${pages.length} páginas.`}
          </h2>
          <p className="mt-2 max-w-3xl text-ink-soft">
            Saída do teste para {roomShortName(room.name)}: {room.duration_minutes} min,{" "}
            {room.student_count} alunos, {resourceList(room.available_resources)}.
          </p>
        </div>
        <Button
          variant="secondary"
          className="print:hidden"
          onClick={() => window.print()}
          icon={<Printer aria-hidden="true" className="h-4 w-4" />}
        >
          Imprimir este bloco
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
        value={tab}
        onChange={(value) => setTab(value as OutputTab)}
        label="Blocos da saída"
      />

      <p className="max-w-3xl text-sm text-ink-soft">{plan.disclaimer}</p>

      <Bastidores plan={plan} simulationId={simulation.id} defaultOpen={showBastidores} />
    </section>
  );
}
