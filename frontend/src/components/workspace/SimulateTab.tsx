"use client";

import { Check, EyeOff, Pause, Play, Users, Zap } from "lucide-react";
import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";

import {
  ApiRequestError,
  listSimulations,
  switchContext,
  type ClassroomConstraintsResponse,
} from "../../lib/api";
import { roomShortName, studentName } from "../../lib/labels";
import { slotsFor } from "../../lib/plan";
import { avatarOf, buildSeats, type RoomCanvas } from "../../lib/room";
import { TONE_LEGEND, sceneState } from "../../lib/sceneState";
import { friendlyName } from "../../lib/studentNames";
import type { TeacherProfile } from "../../lib/teacher";
import { useLessonRun } from "../../lib/useLessonRun";
import { useSimulationStream } from "../../lib/useSimulationStream";
import type { useWorkspace } from "../../lib/workspace";
import type { Placement, StudentProfile } from "../../types/domain";
import { TimeRuler } from "../plan/TimeRuler";
import { RoomScene, teacherSpots } from "../room/RoomScene";
import { LessonPageList } from "../simulation/LessonPageList";
import { LessonUploader } from "../simulation/LessonUploader";
import { RunSimulationCTA } from "../simulation/RunSimulationCTA";
import { SimulationProgressBar } from "../simulation/SimulationProgressBar";
import { Button } from "../ui/Button";
import { Modal } from "../ui/Modal";
import { useToast } from "../ui/Toast";
import { OutputPanel } from "./OutputPanel";

type Workspace = ReturnType<typeof useWorkspace>;

const GLYPHS: Record<string, ReactNode> = {
  stuck: "!",
  doubt: "?",
  overload: <Zap aria-hidden="true" className="h-3.5 w-3.5" strokeWidth={3} />,
  distracted: <EyeOff aria-hidden="true" className="h-3.5 w-3.5" strokeWidth={3} />,
  ok: <Check aria-hidden="true" className="h-3.5 w-3.5" strokeWidth={3.5} />,
  class: <Users aria-hidden="true" className="h-3.5 w-3.5" strokeWidth={3} />,
};
const GLYPH_STYLE: Record<string, string> = {
  stuck: "bg-mark text-white",
  overload: "bg-mark text-white",
  doubt: "bg-hi text-ink",
  distracted: "bg-hi text-ink",
  ok: "bg-board-tint text-board",
  class: "bg-sheet text-ink",
};

function Glyph({ tone }: { tone: string }) {
  return (
    <span
      aria-hidden="true"
      className={`inline-flex h-6 w-6 shrink-0 items-center justify-center rounded-[5px] border-2 border-room-outline font-display text-sm font-bold ${GLYPH_STYLE[tone]}`}
    >
      {GLYPHS[tone]}
    </span>
  );
}

/** Etapa 3: o material, o teste ao vivo no mapa da sala e a saída em três blocos. */
export function SimulateTab({
  room,
  canvas,
  placements,
  students,
  names,
  seatLabel,
  workspace,
  teacher,
  showBastidores,
}: {
  room: ClassroomConstraintsResponse;
  canvas: RoomCanvas;
  placements: Placement[];
  students: StudentProfile[];
  names: Record<string, string>;
  seatLabel: (student: StudentProfile) => string;
  workspace: Workspace;
  teacher: TeacherProfile | null;
  showBastidores: boolean;
}) {
  const { push } = useToast();
  const { state, actions } = workspace;
  const classroom = room.classroom;
  const stream = useSimulationStream(state.simulationId);
  const studentIds = useMemo(() => students.map((student) => student.id), [students]);
  const run = useLessonRun({
    classroomId: classroom.id,
    lessonId: state.lessonId,
    studentIds,
    simulationId: state.simulationId,
    stream,
    onLesson: actions.setLesson,
    onSimulation: actions.setSimulation,
    notify: push,
  });
  const [page, setPage] = useState<number | null>(null);
  const [playing, setPlaying] = useState(false);
  const [switching, setSwitching] = useState<"full" | "judge_only" | null>(null);
  const [switchError, setSwitchError] = useState<string | null>(null);
  const [lastMode, setLastMode] = useState<"full" | "judge_only" | null>(null);
  const stage = useRef<HTMLDivElement>(null);
  const restored = useRef<string | null>(null);

  const status = stream.state.status;
  const simulation = stream.state.simulation;
  const plan = status === "COMPLETED" ? (simulation?.judge_output ?? null) : null;

  // Ao voltar a uma turma sem nada em andamento, o último teste dela reaparece.
  useEffect(() => {
    if (restored.current === classroom.id || state.simulationId || state.lessonId) {
      restored.current = classroom.id;
      return undefined;
    }
    let active = true;
    listSimulations({ classroomId: classroom.id, limit: 1 })
      .then((response) => {
        if (!active) return;
        restored.current = classroom.id;
        const last = response.items[0];
        if (!last || last.status !== "COMPLETED") return;
        actions.setLesson(last.lesson.id);
        actions.setSimulation(last.id);
      })
      .catch(() => undefined);
    return () => {
      active = false;
    };
  }, [actions, classroom.id, state.lessonId, state.simulationId]);

  useEffect(() => {
    actions.setClassroomFingerprint(room.constraint_fingerprint);
  }, [actions, room.constraint_fingerprint]);

  useEffect(() => {
    setLastMode(null);
    setSwitchError(null);
  }, [classroom.id]);

  const slots = useMemo(
    () => (plan && simulation ? slotsFor(plan, simulation.classroom.duration_minutes) : []),
    [plan, simulation],
  );
  const planId = plan?.simulation_id ?? null;

  // Plano pronto: a aula passa na cena página a página.
  useEffect(() => {
    if (!plan || !planId) {
      setPage(null);
      setPlaying(false);
      return;
    }
    actions.setResultFingerprint(plan.context_fingerprint);
    setPage(slots[0]?.page ?? null);
    setPlaying(!window.matchMedia("(prefers-reduced-motion: reduce)").matches);
    // Só ao chegar um plano novo: `slots` e `plan` mudam junto com `planId`.
  }, [planId]);

  useEffect(() => {
    if (!playing || page === null) return undefined;
    const index = slots.findIndex((slot) => slot.page === page);
    if (index < 0 || index >= slots.length - 1) {
      setPlaying(false);
      return undefined;
    }
    const timer = window.setTimeout(() => setPage(slots[index + 1].page), 3600);
    return () => window.clearTimeout(timer);
  }, [playing, page, slots]);

  const seats = useMemo(
    () => buildSeats(canvas.features, classroom.student_count, placements, students),
    [canvas.features, classroom.student_count, placements, students],
  );
  const spots = teacherSpots(canvas.features);
  const scene = sceneState({
    stream: stream.state,
    simulation,
    page,
    students,
    seats,
    spots,
    idleText: run.lesson ? "Pronto para testar" : roomShortName(classroom.name),
  });

  const staleResult = Boolean(
    state.resultFingerprint &&
      state.classroomFingerprint &&
      state.resultFingerprint !== state.classroomFingerprint,
  );
  const showProgress =
    Boolean(state.simulationId) &&
    (run.running || status === "FAILED" || status === "CANCELLED");

  const startRun = (forceReviewed = false) => {
    void run.startRun(forceReviewed);
    stage.current?.scrollIntoView({ block: "start" });
  };

  const handleSwitch = async (mode: "full" | "judge_only") => {
    if (!state.simulationId) return;
    setSwitching(mode);
    setSwitchError(null);
    try {
      const accepted = await switchContext({
        base_simulation_id: state.simulationId,
        target_classroom_id: classroom.id,
        mode,
      });
      setLastMode(mode);
      actions.setSimulation(accepted.simulation_id);
    } catch (error) {
      setSwitchError(
        error instanceof ApiRequestError
          ? error.message
          : "Não foi possível refazer o plano para esta sala. Tente de novo.",
      );
    } finally {
      setSwitching(null);
    }
  };

  const titles = new Map(
    (simulation?.lesson.pages ?? []).map((item) => [item.page_index, item.title_guess]),
  );
  const whoIs = (id: string) => {
    const known = students.find((student) => student.id === id);
    if (known) return friendlyName(known, names);
    const other = simulation?.students.find((student) => student.id === id);
    return other ? studentName(other.pseudonym) : "Aluno";
  };
  const currentIndex = slots.findIndex((slot) => slot.page === page);

  return (
    <div className="space-y-12">
      <div ref={stage} className="grid scroll-mt-6 gap-8 xl:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)] print:hidden">
        <div>
          <RoomScene
            features={canvas.features}
            seats={seats}
            avatar={(id) => avatarOf(id, canvas)}
            label={(student) =>
              scene.anonymous
                ? studentName(student.pseudonym).replace(/^Aluno /, "")
                : seatLabel(student)
            }
            teacher={scene.teacher}
            bubbles={scene.bubbles}
            boardText={scene.boardText}
            description={scene.caption}
          />
          <p className="mt-2 font-bold" aria-live={playing ? "off" : "polite"}>
            {scene.caption}
          </p>

          {plan && slots.length ? (
            <div className="mt-4">
              <div className="flex flex-wrap items-center gap-3">
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => {
                    if (!playing && currentIndex === slots.length - 1) setPage(slots[0].page);
                    setPlaying(!playing);
                  }}
                  icon={
                    playing ? (
                      <Pause aria-hidden="true" className="h-4 w-4" />
                    ) : (
                      <Play aria-hidden="true" className="h-4 w-4" />
                    )
                  }
                >
                  {playing ? "Pausar a aula" : "Passar a aula no mapa"}
                </Button>
                <p className="text-sm text-ink-soft">
                  Ou escolha uma página na régua para ver quem trava nela.
                </p>
              </div>
              <div className="mt-3">
                <TimeRuler
                  label="Páginas da aula no mapa"
                  slots={slots.map((slot) => ({
                    ...slot,
                    stuck:
                      plan.page_by_page_plan.find((item) => item.page_index === slot.page)
                        ?.blocked_students.length ?? 0,
                    title: titles.get(slot.page) ?? undefined,
                  }))}
                  selected={page}
                  onSelect={(next) => {
                    setPlaying(false);
                    setPage(next);
                  }}
                />
              </div>
              {scene.notes.length ? (
                <ul className="mt-3 space-y-2">
                  {scene.notes.map((note) => (
                    <li key={`${note.studentId}-${note.text}`} className="flex items-start gap-2.5">
                      <Glyph tone={note.tone} />
                      <p>
                        <strong>{note.studentId ? whoIs(note.studentId) : "Turma toda"}</strong>
                        {note.why ? `, ${note.why}` : ""}:{" "}
                        {note.studentId ? `“${note.text}”` : note.text}
                      </p>
                    </li>
                  ))}
                </ul>
              ) : null}
            </div>
          ) : null}

          <ul className="mt-4 flex flex-wrap gap-x-5 gap-y-2 text-sm text-ink-soft" aria-label="Legenda dos balões">
            {TONE_LEGEND.map(([tone, text]) => (
              <li key={tone} className="flex items-center gap-1.5">
                <Glyph tone={tone} />
                {text}
              </li>
            ))}
          </ul>
        </div>

        <div className="space-y-6">
          <section aria-labelledby="material-titulo">
            <h2 id="material-titulo" className="text-xl">
              Material da aula
            </h2>
            <div className="mt-3 space-y-4">
              <LessonUploader
                lesson={run.lesson}
                uploading={run.uploading}
                exampleLoading={run.exampleLoading}
                error={run.error}
                onUpload={(file) => void run.upload(file)}
                onExample={() => void run.loadExample()}
              />
              {run.lesson && run.needsReview ? (
                <div className="notice notice-warn">
                  <label className="flex cursor-pointer items-start gap-3 font-bold">
                    <input
                      type="checkbox"
                      checked={run.reviewed}
                      onChange={(event) => run.setReviewed(event.target.checked)}
                      className="mt-0.5 h-5 w-5 shrink-0"
                    />
                    Li o texto abaixo e não há nome nem documento de aluno nele.
                  </label>
                  <details className="mt-2">
                    <summary className="cursor-pointer font-bold">
                      Ver o texto que a IA vai ler
                    </summary>
                    <pre className="mt-2 max-h-56 overflow-auto whitespace-pre-wrap rounded-card border border-hi-line bg-sheet p-3 font-sans text-sm text-ink">
                      {run.sanitizedLesson}
                    </pre>
                  </details>
                </div>
              ) : null}
            </div>
          </section>

          <section aria-labelledby="participam-titulo">
            <h2 id="participam-titulo" className="text-xl">
              Quem lê a aula no teste
            </h2>
            <p className="mt-2">
              {students.map((student) => friendlyName(student, names)).join(", ")} e a
              turma toda, com {classroom.student_count} alunos em {classroom.duration_minutes} min.
            </p>
          </section>

          <RunSimulationCTA
            missing={run.missing}
            running={run.running}
            hasResult={status === "COMPLETED"}
            onRun={() => startRun()}
            onCancel={() => void run.cancel()}
          />

          {showProgress ? (
            <SimulationProgressBar
              state={stream.state}
              students={students}
              onRetry={() => startRun(run.reviewed)}
              onUseExample={() => void run.loadExample()}
            />
          ) : !plan && run.lesson ? (
            <section aria-labelledby="paginas-titulo">
              <h2 id="paginas-titulo" className="text-xl">
                O que os alunos vão ler
              </h2>
              <div className="mt-3">
                <LessonPageList pages={run.lesson.pages} />
              </div>
            </section>
          ) : null}
        </div>
      </div>

      {plan && simulation ? (
        <OutputPanel
          simulation={simulation}
          stale={staleResult}
          lastMode={lastMode}
          switching={switching}
          switchError={switchError}
          targetName={roomShortName(classroom.name)}
          teacher={teacher}
          showBastidores={showBastidores}
          onSwitch={(mode) => void handleSwitch(mode)}
        />
      ) : status === "COMPLETED" ? (
        <p className="text-lg" aria-live="polite">
          Abrindo a saída do teste…
        </p>
      ) : !showProgress ? (
        <p className="max-w-2xl border-l-[3px] border-line-strong pl-4 text-ink-soft print:hidden">
          A saída aparece aqui depois do teste, em três blocos: o plano de aula
          com a linha do tempo, o parecer da turma página por página e os
          materiais que cabem nesta sala.
        </p>
      ) : null}

      <Modal
        open={run.reviewOpen}
        onClose={() => run.setReviewOpen(false)}
        title="Antes de testar, confira o texto da aula"
        description="Nada foi enviado ainda. É assim que a IA vai ler o seu material."
        footer={
          <>
            <Button variant="secondary" onClick={() => run.setReviewOpen(false)}>
              Voltar sem testar
            </Button>
            <Button
              onClick={() => {
                run.setReviewed(true);
                startRun(true);
              }}
              isLoading={run.starting}
            >
              Conferi, testar aula
            </Button>
          </>
        }
      >
        <div className="space-y-3">
          <p>
            Se aparecer nome, matrícula ou outro dado de aluno, volte e troque o
            arquivo.
          </p>
          <pre className="max-h-72 overflow-auto whitespace-pre-wrap rounded-card border border-line bg-paper p-3 font-sans text-sm">
            {run.sanitizedLesson || "Este material não tem texto para conferir."}
          </pre>
        </div>
      </Modal>
    </div>
  );
}
