"use client";

import { Lock } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";

import { ReadingToggle } from "../../components/ReadingToggle";
import { ServiceStatus } from "../../components/ServiceStatus";
import { Button } from "../../components/ui/Button";
import { ToastProvider } from "../../components/ui/Toast";
import { NewClassForm } from "../../components/workspace/NewClassForm";
import { RoomTab } from "../../components/workspace/RoomTab";
import { PlanTab } from "../../components/workspace/PlanTab";
import { SimulateTab } from "../../components/workspace/SimulateTab";
import { StudentsTab } from "../../components/workspace/StudentsTab";
import {
  WorkspaceSidebar,
  type TurmaProgress,
  type WorkspaceStep,
} from "../../components/workspace/WorkspaceSidebar";
import { fetchClassrooms } from "../../lib/api";
import { lerVinculo } from "../../lib/orquestracaoDeTurma";
import { joinList, roomShortName } from "../../lib/labels";
import { shortName, useStudentNames } from "../../lib/studentNames";
import { enterDemo, firstName, useTeacher } from "../../lib/teacher";
import { useTurma } from "../../lib/useTurma";
import { useWorkspace } from "../../lib/workspace";
import type { ClassroomContext, StudentProfile } from "../../types/domain";

const STEPS: WorkspaceStep[] = ["sala", "alunos", "plano", "avaliar"];
const STEP_TITLES: Record<WorkspaceStep, string> = {
  sala: "Contexto da sala",
  alunos: "Alunos",
  plano: "Criar plano de aula",
  avaliar: "Avaliação da aula",
};
const LAST_TURMA = "simulador.turma";

function stepFromUrl(): WorkspaceStep | null {
  const value = new URLSearchParams(window.location.search).get("aba");
  // Links antigos (`?aba=simular`) continuam abrindo a avaliação.
  const normalizado = value === "simular" ? "avaliar" : value;
  return STEPS.includes(normalizado as WorkspaceStep)
    ? (normalizado as WorkspaceStep)
    : null;
}

function StepLocked({
  titulo,
  missing,
  roomReady,
  studentCount,
  onSala,
  onAlunos,
}: {
  titulo: string;
  missing: string[];
  roomReady: boolean;
  studentCount: number;
  onSala: () => void;
  onAlunos: () => void;
}) {
  return (
    <div className="max-w-2xl border-l-[3px] border-line-strong pl-4">
      <p className="flex items-center gap-2 font-bold">
        <Lock aria-hidden="true" className="h-5 w-5" />
        {titulo} ainda está bloqueada.
      </p>
      <p className="mt-2 text-ink-soft">
        Para liberar, falta {joinList(missing)}.
      </p>
      <div className="mt-4 flex flex-wrap gap-3">
        {roomReady ? null : <Button onClick={onSala}>Revisar a sala</Button>}
        {studentCount ? null : (
          <Button
            variant={roomReady ? "primary" : "secondary"}
            onClick={onAlunos}
          >
            Cadastrar alunos
          </Button>
        )}
      </div>
    </div>
  );
}

function Workspace() {
  const { teacher } = useTeacher();
  const workspace = useWorkspace();
  const { state, actions, hydrated } = workspace;
  const { names, remember } = useStudentNames();
  const [classrooms, setClassrooms] = useState<ClassroomContext[] | null>(null);
  const [listError, setListError] = useState(false);
  const [creating, setCreating] = useState(false);
  const [step, setStep] = useState<WorkspaceStep | null>(null);
  const [planGenerated, setPlanGenerated] = useState(false);
  const [showBastidores, setShowBastidores] = useState(false);
  const turma = useTurma(hydrated ? state.classroomId : null);

  const loadClassrooms = useCallback(() => {
    setListError(false);
    fetchClassrooms({ limit: 100 })
      .then((response) => setClassrooms(response.items))
      .catch(() => setListError(true));
  }, []);

  useEffect(() => {
    loadClassrooms();
    setStep(stepFromUrl());
    setShowBastidores(new URLSearchParams(window.location.search).get("bastidores") === "1");
  }, [loadClassrooms]);

  const own = useMemo(() => (classrooms ?? []).filter((item) => !item.is_preset), [classrooms]);
  const presets = useMemo(() => (classrooms ?? []).filter((item) => item.is_preset), [classrooms]);

  // Sem turma na URL, abre a última usada ou a primeira do professor.
  useEffect(() => {
    if (!hydrated || !classrooms || state.classroomId || creating) return;
    let last: string | null = null;
    try {
      last = window.localStorage.getItem(LAST_TURMA);
    } catch {
      last = null;
    }
    const target = own.find((item) => item.id === last) ?? own[0];
    if (target) actions.setClassroom(target.id);
  }, [actions, classrooms, creating, hydrated, own, state.classroomId]);

  useEffect(() => {
    if (!state.classroomId) {
      setPlanGenerated(false);
      return;
    }
    setPlanGenerated(Boolean(lerVinculo(state.classroomId)?.planoGerado));
    try {
      window.localStorage.setItem(LAST_TURMA, state.classroomId);
    } catch {
      // sem armazenamento, a turma volta pela URL
    }
  }, [state.classroomId]);

  const classroom = turma.classroom;
  const progress: TurmaProgress | null = useMemo(() => {
    if (!classroom || !turma.canvas) return null;
    const roomReady = classroom.is_preset || turma.canvas.confirmed;
    return {
      roomReady,
      studentCount: turma.students.length,
      planGenerated,
      missing: [
        ...(roomReady ? [] : ["salvar a sala"]),
        ...(turma.students.length ? [] : ["cadastrar um aluno"]),
      ],
    };
  }, [classroom, planGenerated, turma.canvas, turma.students.length]);
  const unlocked = Boolean(progress && progress.missing.length === 0);

  // Sem etapa escolhida, a turma abre no que falta fazer e fica nela:
  // salvar a sala não tira o professor da tela em que está.
  useEffect(() => {
    if (step !== null || !progress) return;
    if (progress.missing.length > 0) {
      setStep(progress.roomReady ? "alunos" : "sala");
      return;
    }
    // O link de exemplo já traz a aula: abre direto na avaliação.
    setStep(state.lessonId ? "avaliar" : "plano");
  }, [progress, state.lessonId, step]);
  const current: WorkspaceStep = step ?? "sala";

  const goTo = useCallback((next: WorkspaceStep) => {
    setStep(next);
    const params = new URLSearchParams(window.location.search);
    params.set("aba", next);
    window.history.replaceState(null, "", `${window.location.pathname}?${params}`);
    document.getElementById("conteudo")?.focus({ preventScroll: true });
    window.scrollTo({ top: 0 });
  }, []);

  const select = (id: string) => {
    setCreating(false);
    if (id === state.classroomId) return;
    setStep(null);
    const params = new URLSearchParams(window.location.search);
    params.delete("aba");
    window.history.replaceState(null, "", `${window.location.pathname}?${params}`);
    actions.setClassroom(id);
  };

  const seatLabel = useCallback(
    (student: StudentProfile) => shortName(student, names),
    [names],
  );

  const empty = hydrated && classrooms !== null && own.length === 0 && !state.classroomId;
  const showForm = creating || empty;

  return (
    <div className="min-h-screen lg:grid lg:grid-cols-[18.5rem_minmax(0,1fr)]">
      <WorkspaceSidebar
        own={own}
        presets={presets}
        selectedId={state.classroomId}
        step={current}
        progress={showForm ? null : progress}
        creating={showForm}
        onSelect={select}
        onStep={goTo}
        onCreate={() => setCreating(true)}
      />

      <div className="min-w-0">
        <div className="flex items-center justify-between gap-x-6 gap-y-2 border-b border-line px-4 py-3 max-md:flex-wrap sm:px-10 print:hidden">
          <ServiceStatus />
          <div className="flex shrink-0 items-center gap-5">
            <Link
              href="/orquestrar"
              className="nav-link text-sm font-medium text-ink-soft no-underline hover:text-ink"
            >
              Orquestração ao vivo
            </Link>
            <Link
              href="/ajuda"
              className="nav-link text-sm font-medium text-ink-soft no-underline hover:text-ink"
            >
              Como usar
            </Link>
            <ReadingToggle compact />
            <Link
              href={teacher ? "/cadastro" : "/entrar"}
              className="nav-link text-sm font-medium text-ink-soft no-underline hover:text-ink"
            >
              {teacher ? firstName(teacher) : "Entrar"}
            </Link>
          </div>
        </div>

        <main id="conteudo" tabIndex={-1} className="px-4 pb-24 pt-10 outline-none sm:px-10">
          {listError ? (
            <div role="alert" className="notice notice-error max-w-2xl space-y-3">
              <p className="font-bold">Não foi possível carregar as turmas.</p>
              <p>Nada foi perdido. Confira a conexão e tente de novo.</p>
              <Button size="sm" variant="secondary" onClick={loadClassrooms}>
                Tentar de novo
              </Button>
            </div>
          ) : showForm ? (
            <>
              <NewClassForm
                first={own.length === 0}
                onCancel={creating && state.classroomId ? () => setCreating(false) : undefined}
                onCreated={(created) => {
                  setClassrooms((list) => [...(list ?? []), created.classroom]);
                  setCreating(false);
                  setStep("sala");
                  actions.setClassroom(created.classroom.id);
                }}
              />
              {empty && presets.length ? (
                <p className="mt-10 max-w-2xl border-t border-line pt-4 text-ink-soft">
                  Quer ver como fica antes?{" "}
                  <button
                    type="button"
                    className="font-semibold underline decoration-ink/30 underline-offset-4 hover:decoration-ink"
                    onClick={() => select(presets[0].id)}
                  >
                    Abrir a turma de exemplo
                  </button>
                  , que já vem com sala e alunos.
                </p>
              ) : null}
            </>
          ) : turma.error ? (
            <div role="alert" className="notice notice-error max-w-2xl space-y-3">
              <p className="font-bold">{turma.error}</p>
              <Button size="sm" variant="secondary" onClick={turma.reload}>
                Tentar de novo
              </Button>
            </div>
          ) : !classroom || !turma.room || !turma.canvas || !progress || step === null ? (
            <p className="text-lg text-ink-soft" aria-live="polite">
              {classrooms === null || state.classroomId ? "Abrindo a turma…" : ""}
            </p>
          ) : (
            <>
              <header className="mb-8 print:hidden">
                <p className="text-ink-soft">
                  {roomShortName(classroom.name)}, {classroom.grade_level}, {classroom.subject}
                </p>
                <h1 className="mt-1 text-2xl lg:text-3xl">{STEP_TITLES[current]}</h1>
              </header>

              {current === "sala" ? (
                <RoomTab
                  key={classroom.id}
                  classroom={classroom}
                  canvas={turma.canvas}
                  layout={turma.layout}
                  placements={turma.placements}
                  students={turma.students}
                  seatLabel={seatLabel}
                  onSaved={(room, layout) => {
                    turma.setRoom(room);
                    turma.setLayout(layout);
                    setClassrooms((list) =>
                      (list ?? []).map((item) =>
                        item.id === room.classroom.id ? room.classroom : item,
                      ),
                    );
                  }}
                  onGoStudents={() => goTo("alunos")}
                />
              ) : current === "alunos" ? (
                <StudentsTab
                  key={classroom.id}
                  classroom={classroom}
                  canvas={turma.canvas}
                  layout={turma.layout}
                  placements={turma.placements}
                  students={turma.students}
                  names={names}
                  seatLabel={seatLabel}
                  onRemember={remember}
                  onLayout={turma.setLayout}
                  onStudents={turma.setStudents}
                  onGoPlan={() => goTo("plano")}
                  onGoSimulate={() => goTo("avaliar")}
                  canSimulate={unlocked}
                />
              ) : current === "plano" ? (
                unlocked ? (
                  <PlanTab
                    key={classroom.id}
                    classroom={classroom}
                    canvas={turma.canvas}
                    layout={turma.layout}
                    placements={turma.placements}
                    students={turma.students}
                    names={names}
                    onLayout={turma.setLayout}
                    onLesson={actions.setLesson}
                    onGoEvaluate={() => goTo("avaliar")}
                    onGoSala={() => goTo("sala")}
                    onGoAlunos={() => goTo("alunos")}
                    onPlanReady={setPlanGenerated}
                  />
                ) : (
                  <StepLocked
                    titulo="A criação do plano"
                    missing={progress.missing}
                    roomReady={progress.roomReady}
                    studentCount={progress.studentCount}
                    onSala={() => goTo("sala")}
                    onAlunos={() => goTo("alunos")}
                  />
                )
              ) : unlocked ? (
                <SimulateTab
                  room={turma.room}
                  canvas={turma.canvas}
                  placements={turma.placements}
                  students={turma.students}
                  names={names}
                  seatLabel={seatLabel}
                  workspace={workspace}
                  teacher={teacher}
                  showBastidores={showBastidores}
                />
              ) : (
                <StepLocked
                  titulo="A avaliação da aula"
                  missing={progress.missing}
                  roomReady={progress.roomReady}
                  studentCount={progress.studentCount}
                  onSala={() => goTo("sala")}
                  onAlunos={() => goTo("alunos")}
                />
              )}
            </>
          )}
        </main>
      </div>
    </div>
  );
}

/** Sem conta, o planejamento abre só pela demonstração explícita. */
function WorkspaceEntry() {
  const router = useRouter();
  const { teacher, ready, demo } = useTeacher();
  const [allowed, setAllowed] = useState(false);

  useEffect(() => {
    if (!ready) return;
    if (teacher || demo) {
      setAllowed(true);
      return;
    }
    const params = new URLSearchParams(window.location.search);
    const demoLink =
      params.has("classroom") ||
      params.get("bastidores") === "1" ||
      params.get("demo") === "1";
    if (demoLink) {
      enterDemo();
      setAllowed(true);
      return;
    }
    router.replace("/entrar");
  }, [demo, ready, router, teacher]);

  if (!ready || !allowed) {
    return (
      <p
        className="flex min-h-screen items-center justify-center px-6 text-lg text-ink-soft"
        aria-live="polite"
      >
        Verificando seu acesso…
      </p>
    );
  }
  return <Workspace />;
}

export default function PlanejarPage() {
  return (
    <ToastProvider>
      <WorkspaceEntry />
    </ToastProvider>
  );
}
