"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import {
  ApiRequestError,
  cancelSimulation,
  fetchLessons,
  fetchStudents,
  runSimulation,
  uploadLesson,
} from "../../lib/api";
import type { SimulationStreamState } from "../../lib/useSimulationStream";
import type { LessonDocument, StudentProfile } from "../../types/domain";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";
import { Modal } from "../ui/Modal";
import { useToast } from "../ui/Toast";
import { LessonPageList } from "./LessonPageList";
import { LessonUploader } from "./LessonUploader";
import { RunSimulationCTA } from "./RunSimulationCTA";
import { SimulationProgressBar } from "./SimulationProgressBar";

const TERMINAL = new Set(["COMPLETED", "FAILED", "CANCELLED"]);

function messageOf(error: unknown): string {
  if (error instanceof ApiRequestError) return error.message;
  return "Não foi possível concluir a operação.";
}

function newKey(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

export function SimulationSection({
  classroomId,
  lessonId,
  studentIds,
  simulationId,
  stream,
  onLesson,
  onSimulation,
}: {
  classroomId: string | null;
  lessonId: string | null;
  studentIds: string[];
  simulationId: string | null;
  stream: { state: SimulationStreamState; reconnect: () => void };
  onLesson: (id: string | null) => void;
  onSimulation: (id: string | null) => void;
}) {
  const { push } = useToast();
  const [lesson, setLesson] = useState<LessonDocument | null>(null);
  const [selectedStudents, setSelectedStudents] = useState<StudentProfile[]>([]);
  const [uploading, setUploading] = useState(false);
  const [exampleLoading, setExampleLoading] = useState(false);
  const [starting, setStarting] = useState(false);
  const [reviewed, setReviewed] = useState(false);
  const [reviewOpen, setReviewOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const intent = useRef("");

  const lessonKey = lessonId ?? "";
  const studentsKey = studentIds.join(",");

  useEffect(() => {
    let active = true;
    if (!lessonKey) {
      setLesson(null);
      setReviewed(false);
      return () => {
        active = false;
      };
    }
    fetchLessons()
      .then((response) => {
        if (!active) return;
        const found =
          response.items.find((item) => item.id === lessonKey) ?? null;
        setLesson(found);
        setReviewed(!found?.anonymization_audit_id);
        if (!found) setError("O material selecionado não está mais disponível.");
      })
      .catch((cause) => {
        if (active) setError(messageOf(cause));
      });
    return () => {
      active = false;
    };
  }, [lessonKey]);

  useEffect(() => {
    let active = true;
    if (!classroomId || !studentIds.length) {
      setSelectedStudents([]);
      return () => {
        active = false;
      };
    }
    fetchStudents(classroomId)
      .then((response) => {
        if (!active) return;
        const wanted = new Set(studentIds);
        setSelectedStudents(
          response.items.filter((student) => wanted.has(student.id)),
        );
      })
      .catch(() => {
        if (active) setSelectedStudents([]);
      });
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [classroomId, studentsKey]);

  const loadExample = useCallback(async () => {
    setExampleLoading(true);
    setError(null);
    try {
      const response = await fetchLessons();
      const example =
        response.items.find((item) => item.id === "les_demo_mat") ??
        response.items[0];
      if (!example) {
        setError("A aula de exemplo não está disponível. Faça o seed da API.");
        return;
      }
      setLesson(example);
      setReviewed(!example.anonymization_audit_id);
      onLesson(example.id);
      onSimulation(null);
    } catch (cause) {
      setError(messageOf(cause));
    } finally {
      setExampleLoading(false);
    }
  }, [onLesson, onSimulation]);

  const upload = async (file: File) => {
    setUploading(true);
    setError(null);
    try {
      const response = await uploadLesson(file);
      setLesson(response.lesson);
      setReviewed(false);
      onLesson(response.lesson.id);
      onSimulation(null);
      push("Aula extraída e sanitizada localmente.", "success");
    } catch (cause) {
      setError(messageOf(cause));
      push(messageOf(cause), "danger");
    } finally {
      setUploading(false);
    }
  };

  const startRun = async (forceReviewed = false) => {
    if (!classroomId || !lesson || !studentIds.length) return;
    const executing = Boolean(
      starting ||
        (simulationId && !stream.state.status) ||
        (stream.state.status && !TERMINAL.has(stream.state.status)),
    );
    if (executing) return;
    setStarting(true);
    setError(null);
    intent.current = newKey();
    try {
      const accepted = await runSimulation(
        {
          classroom_id: classroomId,
          lesson_id: lesson.id,
          student_ids: studentIds,
          reviewed: forceReviewed || reviewed,
        },
        intent.current,
      );
      setReviewOpen(false);
      onSimulation(accepted.simulation_id);
    } catch (cause) {
      if (
        cause instanceof ApiRequestError &&
        cause.code === "PRIVACY_REVIEW_REQUIRED"
      ) {
        setReviewOpen(true);
        setError(cause.message);
      } else {
        setError(messageOf(cause));
        push(messageOf(cause), "danger");
      }
    } finally {
      setStarting(false);
    }
  };

  const cancel = async () => {
    if (!simulationId) return;
    try {
      await cancelSimulation(simulationId);
      push("Cancelamento solicitado.", "info");
    } catch (cause) {
      push(messageOf(cause), "danger");
    }
  };

  const running = Boolean(
    starting ||
      (simulationId && !stream.state.status) ||
      (stream.state.status && !TERMINAL.has(stream.state.status)),
  );
  const requirements = [
    { label: "Sala escolhida", ok: Boolean(classroomId) },
    { label: "Ao menos 1 aluno selecionado", ok: studentIds.length > 0 },
    { label: "Aula carregada", ok: Boolean(lesson) },
  ];
  const canRun = requirements.every((item) => item.ok);
  const sanitizedLesson = lesson
    ? lesson.pages.map((page) => page.sanitized_text).join("\n\n")
    : "";

  return (
    <div className="space-y-5">
      <LessonUploader
        lesson={lesson}
        uploading={uploading}
        exampleLoading={exampleLoading}
        error={error}
        onUpload={(file) => void upload(file)}
        onExample={() => void loadExample()}
      />

      {lesson ? (
        <>
          {lesson.anonymization_audit_id ? (
            <div className="rounded-card border border-amber-200 bg-amber-50 p-3 text-sm text-amber-950">
              <label className="flex items-start gap-2 font-semibold">
                <input
                  type="checkbox"
                  checked={reviewed}
                  onChange={(event) => setReviewed(event.target.checked)}
                  className="mt-0.5 h-5 w-5 rounded border-slate-300"
                />
                Revisei o texto sanitizado da aula.
              </label>
              <p className="mt-1">
                O primeiro uso desta aula exige confirmação humana. Se você
                disparar sem marcar, a API devolve `409` e pediremos a
                confirmação em um passo explícito.
              </p>
              <details className="mt-2">
                <summary className="cursor-pointer font-semibold">
                  Ver texto sanitizado da aula
                </summary>
                <pre className="mt-2 max-h-56 overflow-auto whitespace-pre-wrap rounded-card bg-white p-3 text-xs text-slate-800">
                  {sanitizedLesson}
                </pre>
              </details>
            </div>
          ) : (
            <p className="flex flex-wrap items-center gap-2 text-sm text-slate-700">
              <Badge tone="success">Material compartilhado</Badge>
              Aula de exemplo já validada; sem revisão pendente.
            </p>
          )}
          <LessonPageList pages={lesson.pages} />
        </>
      ) : null}

      <RunSimulationCTA
        requirements={requirements}
        canRun={canRun}
        running={running}
        onRun={() => void startRun()}
        onCancel={() => void cancel()}
      />

      {simulationId || stream.state.status ? (
        <SimulationProgressBar
          state={stream.state}
          students={selectedStudents}
          onRetry={() => void startRun(reviewed)}
          onUseExample={() => void loadExample()}
        />
      ) : null}

      <Modal
        open={reviewOpen}
        onClose={() => setReviewOpen(false)}
        title="Revise o texto sanitizado da aula"
        description="A API bloqueou o envio até a confirmação humana. Nada foi enviado ao provedor."
        footer={
          <>
            <Button variant="secondary" onClick={() => setReviewOpen(false)}>
              Voltar e revisar
            </Button>
            <Button
              onClick={() => {
                setReviewed(true);
                void startRun(true);
              }}
              isLoading={starting}
            >
              Revisei o texto sanitizado
            </Button>
          </>
        }
      >
        <div className="space-y-3">
          <p className="text-sm text-slate-700">
            Confira o material abaixo. Se houver qualquer identificador visível,
            volte e troque o arquivo.
          </p>
          <pre className="max-h-72 overflow-auto whitespace-pre-wrap rounded-card border border-slate-200 bg-slate-50 p-3 text-xs text-slate-800">
            {sanitizedLesson || "Sem texto sanitizado para exibir."}
          </pre>
        </div>
      </Modal>
    </div>
  );
}
