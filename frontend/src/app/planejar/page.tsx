"use client";

import { X } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";

import { ServiceStatus } from "../../components/ServiceStatus";
import { SiteHeader } from "../../components/SiteHeader";
import { ContextConfigurator } from "../../components/classroom/ContextConfigurator";
import {
  PrepChunk,
  PrepSentence,
  type PrepPanel,
} from "../../components/plan/PrepSentence";
import { LessonPageList } from "../../components/simulation/LessonPageList";
import { LessonUploader } from "../../components/simulation/LessonUploader";
import { ResultSection } from "../../components/simulation/ResultSection";
import { RunSimulationCTA } from "../../components/simulation/RunSimulationCTA";
import { SimulationProgressBar } from "../../components/simulation/SimulationProgressBar";
import { StudentRoster } from "../../components/students/StudentRoster";
import { Button, buttonClass } from "../../components/ui/Button";
import { Modal } from "../../components/ui/Modal";
import { ToastProvider, useToast } from "../../components/ui/Toast";
import {
  ApiRequestError,
  switchContext,
  type ClassroomConstraintsResponse,
} from "../../lib/api";
import { resourceList, roomShortName, studentNames } from "../../lib/labels";
import { firstName, useTeacher } from "../../lib/teacher";
import { useLessonRun } from "../../lib/useLessonRun";
import { useSimulationStream } from "../../lib/useSimulationStream";
import { useWorkspace } from "../../lib/workspace";
import type { StudentProfile } from "../../types/domain";

const PANEL_TITLES: Record<PrepPanel, string> = {
  sala: "A sala",
  alunos: "Alunos acompanhados",
  aula: "Material da aula",
};

function Planner() {
  const { push } = useToast();
  const { teacher } = useTeacher();
  const { state, actions, hydrated } = useWorkspace();
  const stream = useSimulationStream(state.simulationId);
  const [panel, setPanel] = useState<PrepPanel | null>(null);
  const [room, setRoom] = useState<ClassroomConstraintsResponse | null>(null);
  const [students, setStudents] = useState<StudentProfile[]>([]);
  const [switching, setSwitching] = useState<"full" | "judge_only" | null>(null);
  const [switchError, setSwitchError] = useState<string | null>(null);
  const [lastMode, setLastMode] = useState<"full" | "judge_only" | null>(null);
  const [showBastidores, setShowBastidores] = useState(false);
  const openedOnce = useRef(false);
  const stage = useRef<HTMLDivElement>(null);

  const run = useLessonRun({
    classroomId: state.classroomId,
    lessonId: state.lessonId,
    studentIds: state.studentIds,
    simulationId: state.simulationId,
    stream,
    onLesson: actions.setLesson,
    onSimulation: actions.setSimulation,
    notify: push,
  });

  const staleResult = Boolean(
    state.resultFingerprint &&
      state.classroomFingerprint &&
      state.resultFingerprint !== state.classroomFingerprint,
  );

  useEffect(() => {
    setShowBastidores(
      new URLSearchParams(window.location.search).get("bastidores") === "1",
    );
  }, []);

  // Sem material, o painel de envio já abre: é o primeiro passo de quem chega.
  useEffect(() => {
    if (!hydrated || openedOnce.current) return;
    openedOnce.current = true;
    if (!state.lessonId) setPanel("aula");
  }, [hydrated, state.lessonId]);

  // Material pronto e sem conferência pendente: o painel fecha e a tela fica com o botão de testar.
  const lessonReady = run.lesson?.id ?? null;
  const needsReview = run.needsReview;
  useEffect(() => {
    if (lessonReady && !needsReview) {
      setPanel((current) => (current === "aula" ? null : current));
    }
  }, [lessonReady, needsReview]);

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

  const togglePanel = useCallback(
    (next: PrepPanel) => setPanel((current) => (current === next ? null : next)),
    [],
  );

  const startRun = (forceReviewed = false) => {
    setPanel(null);
    void run.startRun(forceReviewed);
    stage.current?.scrollIntoView({ block: "start" });
  };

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
          : "Não foi possível refazer o plano para a nova sala. Tente de novo.",
      );
    } finally {
      setSwitching(null);
    }
  };

  const classroom = room?.classroom ?? null;
  // O servidor troca o nome do arquivo por um id; o título da primeira página diz mais.
  const lessonTitle = run.lesson
    ? run.lesson.pages[0]?.title_guess
      ? `“${run.lesson.pages[0].title_guess}”`
      : run.lesson.filename
    : "";
  const selected = students.filter((student) => state.studentIds.includes(student.id));
  const status = stream.state.status;
  const simulation = stream.state.simulation;
  const showProgress =
    Boolean(state.simulationId) &&
    (run.running || status === "FAILED" || status === "CANCELLED");
  const showResult = !showProgress && status === "COMPLETED";

  return (
    <>
      <SiteHeader variant="app" />
      <main id="conteudo" tabIndex={-1} className="mx-auto max-w-6xl px-4 pb-20 pt-8 outline-none sm:px-6">
        <div className="print:hidden">
          <div className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-card border border-board-line bg-board-tint px-4 py-3">
            <p className="text-sm text-ink">
              <strong className="text-board">Novo fluxo completo com DeepSeek ao vivo:</strong>{" "}
              fotos da sala com confirmação das cadeiras, descrição da turma/alunos, capítulo base do livro e documento de slides.
            </p>
            <Link href="/orquestrar" className={buttonClass({ size: "sm" })}>
              Abrir orquestração ao vivo
            </Link>
          </div>

          <h1 className="text-2xl">
            {teacher ? `Olá, ${firstName(teacher)}. ` : ""}
            Como é a aula que você vai testar?
          </h1>

          <div className="mt-5">
            <PrepSentence>
              Uma aula de{" "}
              <PrepChunk
                panel="sala"
                active={panel === "sala"}
                missing={hydrated && !classroom && !state.classroomId}
                onToggle={togglePanel}
              >
                {classroom
                  ? `${classroom.duration_minutes} min para ${roomShortName(classroom.name)}, com ${classroom.student_count} alunos, ${resourceList(classroom.available_resources)}`
                  : state.classroomId
                    ? "carregando a sala…"
                    : "escolha a sala"}
              </PrepChunk>
              , acompanhando de perto{" "}
              <PrepChunk
                panel="alunos"
                active={panel === "alunos"}
                missing={hydrated && Boolean(classroom) && selected.length === 0}
                onToggle={togglePanel}
              >
                {selected.length
                  ? studentNames(selected.map((student) => student.pseudonym))
                  : "nenhum aluno ainda"}
              </PrepChunk>
              . O material é{" "}
              <PrepChunk
                panel="aula"
                active={panel === "aula"}
                missing={hydrated && !run.lesson}
                onToggle={togglePanel}
              >
                {run.lesson
                  ? `${lessonTitle}, com ${run.lesson.total_pages} ${run.lesson.total_pages === 1 ? "página" : "páginas"}`
                  : "o que falta enviar"}
              </PrepChunk>
              .
            </PrepSentence>
            <p className="mt-2 text-sm text-ink-soft">
              Toque em um trecho sublinhado para mudar.
            </p>
          </div>

          <div className="mt-6 flex flex-wrap items-center justify-between gap-x-8 gap-y-4">
            <RunSimulationCTA
              missing={run.missing}
              running={run.running}
              hasResult={status === "COMPLETED"}
              onRun={() => startRun()}
              onCancel={() => void run.cancel()}
            />
            <ServiceStatus />
          </div>

          {run.error && panel !== "aula" ? (
            <p role="alert" className="notice notice-error mt-4">
              {run.error}
            </p>
          ) : null}

          {(["sala", "alunos", "aula"] as const).map((key) => (
            <section
              key={key}
              id={`painel-${key}`}
              aria-labelledby={`painel-${key}-titulo`}
              hidden={panel !== key}
              className="mt-6 scroll-mt-6 rounded-card border border-line bg-sheet p-5 sm:p-6"
            >
              <div className="mb-4 flex items-center justify-between gap-4">
                <h2 id={`painel-${key}-titulo`} className="text-xl">
                  {PANEL_TITLES[key]}
                </h2>
                <Button
                  variant="ghost"
                  size="sm"
                  onClick={() => setPanel(null)}
                  icon={<X aria-hidden="true" className="h-4 w-4" />}
                >
                  Fechar
                </Button>
              </div>
              {key === "sala" ? (
                <ContextConfigurator
                  classroomId={state.classroomId}
                  onSelect={actions.setClassroom}
                  onFingerprint={actions.setClassroomFingerprint}
                  onLoaded={setRoom}
                />
              ) : key === "alunos" ? (
                <StudentRoster
                  classroomId={state.classroomId}
                  selectedIds={state.studentIds}
                  onToggle={actions.toggleStudent}
                  onSelectMany={actions.setStudents}
                  onSaved={() => undefined}
                  onLoaded={setStudents}
                />
              ) : (
                <div className="space-y-5">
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
                      <p className="mt-1">
                        É assim que a IA vai ler o seu material. A confirmação é
                        pedida na primeira vez que cada aula é testada.
                      </p>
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
              )}
            </section>
          ))}
        </div>

        <div ref={stage} className="mt-12 scroll-mt-6 print:mt-0">
          {showProgress ? (
            <SimulationProgressBar
              state={stream.state}
              students={selected}
              onRetry={() => startRun(run.reviewed)}
              onUseExample={() => void run.loadExample()}
            />
          ) : showResult && simulation ? (
            <ResultSection
              simulation={simulation}
              activeTab={state.activeTab}
              onTab={actions.setTab}
              stale={staleResult}
              lastMode={lastMode}
              switching={switching}
              switchError={switchError}
              targetName={classroom ? roomShortName(classroom.name) : undefined}
              teacher={teacher}
              showBastidores={showBastidores}
              onSwitch={(mode) => void handleSwitch(mode)}
            />
          ) : showResult ? (
            <p className="text-lg" aria-live="polite">
              Abrindo o plano…
            </p>
          ) : run.lesson ? (
            <section aria-labelledby="paginas-titulo">
              <h2 id="paginas-titulo" className="text-2xl">
                O que os alunos vão ler
              </h2>
              <p className="mt-2 max-w-2xl text-ink-soft">
                Estas são as páginas do seu material. No teste, cada aluno
                acompanhado e a turma leem uma por uma, e o plano mostra onde
                cada um trava e o que fazer.
              </p>
              <div className="mt-5 max-w-3xl">
                <LessonPageList pages={run.lesson.pages} />
              </div>
            </section>
          ) : (
            <p className="max-w-2xl border-l-[3px] border-line-strong pl-4 text-ink-soft">
              O plano aparece aqui depois do teste: uma linha do tempo da aula, o
              que fazer em cada página e o PEI de cada aluno acompanhado.
            </p>
          )}
        </div>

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
      </main>
    </>
  );
}

export default function PlanejarPage() {
  return (
    <ToastProvider>
      <Planner />
    </ToastProvider>
  );
}
