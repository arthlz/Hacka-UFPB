"use client";

import { useEffect, useMemo, useReducer, useState } from "react";

export type WorkspaceTab = "blockers" | "plan" | "pei";

export interface WorkspaceState {
  classroomId: string | null;
  classroomFingerprint: string | null;
  lessonId: string | null;
  studentIds: string[];
  simulationId: string | null;
  activeTab: WorkspaceTab;
  resultFingerprint: string | null;
}

export type WorkspaceAction =
  | { type: "hydrate"; value: Partial<WorkspaceState> }
  | { type: "classroom"; id: string | null; fingerprint?: string | null }
  | { type: "lesson"; id: string | null }
  | { type: "students"; ids: string[] }
  | { type: "toggleStudent"; id: string }
  | { type: "simulation"; id: string | null }
  | { type: "tab"; tab: WorkspaceTab }
  | { type: "classroomFingerprint"; value: string | null }
  | { type: "resultFingerprint"; value: string | null }
  | { type: "reset" };

const INITIAL: WorkspaceState = {
  classroomId: null,
  classroomFingerprint: null,
  lessonId: null,
  studentIds: [],
  simulationId: null,
  activeTab: "blockers",
  resultFingerprint: null,
};

function reducer(state: WorkspaceState, action: WorkspaceAction): WorkspaceState {
  switch (action.type) {
    case "hydrate":
      return { ...state, ...action.value };
    case "classroom":
      return {
        ...state,
        classroomId: action.id,
        classroomFingerprint: action.fingerprint ?? null,
        studentIds:
          action.id === state.classroomId ? state.studentIds : [],
      };
    case "lesson":
      return {
        ...state,
        lessonId: action.id,
        simulationId: null,
        resultFingerprint: null,
      };
    case "students":
      return { ...state, studentIds: action.ids, simulationId: null };
    case "toggleStudent": {
      const selected = state.studentIds.includes(action.id)
        ? state.studentIds.filter((id) => id !== action.id)
        : [...state.studentIds, action.id];
      return { ...state, studentIds: selected, simulationId: null };
    }
    case "simulation":
      return {
        ...state,
        simulationId: action.id,
        resultFingerprint:
          action.id && action.id !== state.simulationId
            ? null
            : state.resultFingerprint,
      };
    case "tab":
      return { ...state, activeTab: action.tab };
    case "classroomFingerprint":
      return { ...state, classroomFingerprint: action.value };
    case "resultFingerprint":
      return { ...state, resultFingerprint: action.value };
    case "reset":
      return INITIAL;
  }
}

function queryState(): Partial<WorkspaceState> {
  if (typeof window === "undefined") return {};
  const params = new URLSearchParams(window.location.search);
  const classroomId = params.get("classroom");
  const lessonId = params.get("lesson");
  return {
    ...(classroomId ? { classroomId } : {}),
    ...(lessonId ? { lessonId } : {}),
  };
}

export function useWorkspace() {
  const [state, dispatch] = useReducer(reducer, INITIAL);
  const [hydrated, setHydrated] = useState(false);

  useEffect(() => {
    dispatch({ type: "hydrate", value: queryState() });
    setHydrated(true);
  }, []);

  useEffect(() => {
    if (!hydrated || typeof window === "undefined") return;
    const params = new URLSearchParams(window.location.search);
    for (const [key, value] of [
      ["classroom", state.classroomId],
      ["lesson", state.lessonId],
    ] as const) {
      if (value) params.set(key, value);
      else params.delete(key);
    }
    const next = params.toString();
    const current = window.location.search.replace(/^\?/, "");
    if (next !== current) {
      window.history.replaceState(
        null,
        "",
        `${window.location.pathname}${next ? `?${next}` : ""}${window.location.hash}`,
      );
    }
  }, [hydrated, state.classroomId, state.lessonId]);

  const actions = useMemo(
    () => ({
      setClassroom: (id: string | null, fingerprint?: string | null) =>
        dispatch({ type: "classroom", id, fingerprint }),
      setClassroomFingerprint: (value: string | null) =>
        dispatch({ type: "classroomFingerprint", value }),
      setLesson: (id: string | null) => dispatch({ type: "lesson", id }),
      setStudents: (ids: string[]) => dispatch({ type: "students", ids }),
      toggleStudent: (id: string) => dispatch({ type: "toggleStudent", id }),
      setSimulation: (id: string | null) => dispatch({ type: "simulation", id }),
      setTab: (tab: WorkspaceTab) => dispatch({ type: "tab", tab }),
      setResultFingerprint: (value: string | null) =>
        dispatch({ type: "resultFingerprint", value }),
      reset: () => dispatch({ type: "reset" }),
    }),
    [],
  );

  return { state, dispatch, actions, hydrated };
}
