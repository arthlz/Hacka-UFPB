"use client";

import { useCallback, useEffect, useRef, useState } from "react";

import {
  ApiRequestError,
  cancelSimulation,
  fetchLessons,
  runSimulation,
  uploadLesson,
} from "./api";
import type { SimulationStreamState } from "./useSimulationStream";
import type { LessonDocument } from "../types/domain";

const TERMINAL = new Set(["COMPLETED", "FAILED", "CANCELLED"]);
export const EXAMPLE_LESSON_ID = "les_demo_mat";

function messageOf(error: unknown): string {
  if (error instanceof ApiRequestError) return error.message;
  return "Não foi possível concluir a operação. Tente de novo.";
}

function newKey(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

export type Notify = (message: string, tone?: "info" | "success" | "danger") => void;

/** Material da aula e disparo do teste: envio, revisão de privacidade, início e cancelamento. */
export function useLessonRun({
  classroomId,
  lessonId,
  studentIds,
  simulationId,
  stream,
  onLesson,
  onSimulation,
  notify,
}: {
  classroomId: string | null;
  lessonId: string | null;
  studentIds: string[];
  simulationId: string | null;
  stream: { state: SimulationStreamState; reconnect: () => void };
  onLesson: (id: string | null) => void;
  onSimulation: (id: string | null) => void;
  notify: Notify;
}) {
  const [lesson, setLesson] = useState<LessonDocument | null>(null);
  const [uploading, setUploading] = useState(false);
  const [exampleLoading, setExampleLoading] = useState(false);
  const [starting, setStarting] = useState(false);
  const [reviewed, setReviewed] = useState(false);
  const [reviewOpen, setReviewOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const intent = useRef("");

  const lessonKey = lessonId ?? "";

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
        if (!found) {
          setError("Este material não está mais disponível. Envie o PDF de novo.");
        }
      })
      .catch((cause) => {
        if (active) setError(messageOf(cause));
      });
    return () => {
      active = false;
    };
  }, [lessonKey]);

  const loadExample = useCallback(async () => {
    setExampleLoading(true);
    setError(null);
    try {
      const response = await fetchLessons();
      const example =
        response.items.find((item) => item.id === EXAMPLE_LESSON_ID) ??
        response.items[0];
      if (!example) {
        setError("A aula de exemplo não está disponível agora. Envie um PDF seu.");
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
      notify("Material enviado. Nomes e documentos foram retirados do texto.", "success");
    } catch (cause) {
      setError(messageOf(cause));
      notify(messageOf(cause), "danger");
    } finally {
      setUploading(false);
    }
  };

  const running = Boolean(
    starting ||
      (simulationId && !stream.state.status) ||
      (stream.state.status && !TERMINAL.has(stream.state.status)),
  );

  const startRun = async (forceReviewed = false) => {
    if (!classroomId || !lesson || !studentIds.length || running) return;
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
      } else {
        setError(messageOf(cause));
        notify(messageOf(cause), "danger");
      }
    } finally {
      setStarting(false);
    }
  };

  const cancel = async () => {
    if (!simulationId) return;
    try {
      await cancelSimulation(simulationId);
      notify("Teste cancelado.", "info");
    } catch (cause) {
      notify(messageOf(cause), "danger");
    }
  };

  const missing = [
    ...(classroomId ? [] : ["a sala"]),
    ...(studentIds.length ? [] : ["ao menos um aluno"]),
    ...(lesson ? [] : ["o material da aula"]),
  ];

  return {
    lesson,
    uploading,
    exampleLoading,
    starting,
    running,
    reviewed,
    setReviewed,
    reviewOpen,
    setReviewOpen,
    error,
    missing,
    canRun: missing.length === 0,
    needsReview: Boolean(lesson?.anonymization_audit_id),
    sanitizedLesson: lesson
      ? lesson.pages.map((page) => page.sanitized_text).join("\n\n")
      : "",
    upload,
    loadExample,
    startRun,
    cancel,
  };
}
