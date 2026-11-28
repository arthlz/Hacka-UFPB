"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { RefreshCw } from "lucide-react";

import {
  ApiRequestError,
  fetchClassroom,
  fetchClassrooms,
  updateClassroom,
  type ClassroomConstraintsResponse,
} from "../../lib/api";
import { useToast } from "../ui/Toast";
import { Button } from "../ui/Button";
import { Skeleton } from "../ui/Skeleton";
import { NOISE_LABELS, RESOURCE_LABELS } from "../../lib/labels";
import { RoomLimits } from "./RoomLimits";
import { DEFAULT_ROOM_ID, RoomPicker } from "./RoomPicker";
import type {
  ClassroomContext,
  ClassroomResource,
  NoiseLevel,
} from "../../types/domain";

const RESOURCE_OPTIONS = Object.keys(RESOURCE_LABELS) as ClassroomResource[];
const NOISE_OPTIONS = Object.keys(NOISE_LABELS) as NoiseLevel[];

function editable(room: ClassroomContext) {
  return {
    duration_minutes: room.duration_minutes,
    student_count: room.student_count,
    noise_level: room.noise_level,
    available_resources: [...room.available_resources].sort(),
    teaching_assistant_present: room.teaching_assistant_present,
  };
}

function messageOf(error: unknown): string {
  if (error instanceof ApiRequestError) return error.message;
  return "O Simulador não respondeu. Tente de novo em instantes.";
}

export function ContextConfigurator({
  classroomId,
  onSelect,
  onFingerprint,
  onLoaded,
}: {
  classroomId: string | null;
  onSelect: (id: string, fingerprint?: string | null) => void;
  onFingerprint: (fingerprint: string | null) => void;
  /** Avisa a página sobre a sala carregada, para a frase de preparação. */
  onLoaded?: (response: ClassroomConstraintsResponse | null) => void;
}) {
  const { push } = useToast();
  const [classrooms, setClassrooms] = useState<ClassroomContext[]>([]);
  const [constraints, setConstraints] =
    useState<ClassroomConstraintsResponse | null>(null);
  const [draft, setDraft] = useState<ReturnType<typeof editable> | null>(null);
  const [loadingList, setLoadingList] = useState(true);
  const [loadingConstraints, setLoadingConstraints] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [attempt, setAttempt] = useState(0);

  const loadClassrooms = useCallback(async () => {
    setLoadingList(true);
    setError(null);
    try {
      const response = await fetchClassrooms();
      setClassrooms(response.items);
    } catch (cause) {
      setError(messageOf(cause));
    } finally {
      setLoadingList(false);
    }
  }, []);

  useEffect(() => {
    void loadClassrooms();
  }, [loadClassrooms]);

  useEffect(() => {
    if (!classroomId) {
      if (classrooms.length) {
        const preferred =
          classrooms.find((room) => room.id === DEFAULT_ROOM_ID) ?? classrooms[0];
        onSelect(preferred.id);
      }
      return;
    }
    let active = true;
    setLoadingConstraints(true);
    setError(null);
    setConstraints(null);
    setDraft(null);
    fetchClassroom(classroomId)
      .then((response) => {
        if (!active) return;
        setConstraints(response);
        setDraft(editable(response.classroom));
        onFingerprint(response.constraint_fingerprint);
      })
      .catch((cause) => {
        if (active) setError(messageOf(cause));
      })
      .finally(() => {
        if (active) setLoadingConstraints(false);
      });
    return () => {
      active = false;
    };
  }, [classroomId, classrooms, onFingerprint, onSelect, attempt]);

  useEffect(() => {
    onLoaded?.(constraints);
  }, [constraints, onLoaded]);

  const dirty = useMemo(() => {
    if (!constraints || !draft) return false;
    return (
      JSON.stringify(editable(constraints.classroom)) !== JSON.stringify(draft)
    );
  }, [constraints, draft]);

  const apply = async () => {
    if (!constraints || !draft) return;
    setSaving(true);
    setError(null);
    try {
      const response = await updateClassroom(constraints.classroom.id, {
        duration_minutes: draft.duration_minutes,
        student_count: draft.student_count,
        noise_level: draft.noise_level,
        available_resources: draft.available_resources,
        teaching_assistant_present: draft.teaching_assistant_present,
      });
      setConstraints(response);
      setDraft(editable(response.classroom));
      onSelect(response.classroom.id, response.constraint_fingerprint);
      onFingerprint(response.constraint_fingerprint);
      push("Ajustes da sala salvos.", "success");
    } catch (cause) {
      setError(messageOf(cause));
      push(messageOf(cause), "danger");
    } finally {
      setSaving(false);
    }
  };

  const toggleResource = (resource: ClassroomResource) => {
    setDraft((current) => {
      if (!current) return current;
      const selected = current.available_resources.includes(resource);
      return {
        ...current,
        available_resources: (
          selected
            ? current.available_resources.filter((item) => item !== resource)
            : [...current.available_resources, resource]
        ).sort(),
      };
    });
  };

  return (
    <div className="space-y-6">
      {loadingList ? (
        <div className="grid gap-3 md:grid-cols-2" aria-busy="true">
          <Skeleton className="h-24" />
          <Skeleton className="h-24" />
        </div>
      ) : error && !classrooms.length ? null : (
        <RoomPicker
          classrooms={classrooms}
          selectedId={classroomId}
          onSelect={(id) => onSelect(id)}
          disabled={saving}
        />
      )}

      {error ? (
        <div
          role="alert"
          className="notice notice-error flex flex-wrap items-center justify-between gap-3"
        >
          <span>{error}</span>
          <Button
            size="sm"
            variant="secondary"
            onClick={() => {
              if (!classrooms.length) void loadClassrooms();
              setAttempt((value) => value + 1);
            }}
            icon={<RefreshCw aria-hidden="true" className="h-4 w-4" />}
          >
            Tentar de novo
          </Button>
        </div>
      ) : null}

      {loadingConstraints && !constraints ? (
        <div className="space-y-2" aria-busy="true">
          <Skeleton className="h-6 w-64" />
          <Skeleton className="h-6 w-full max-w-xl" />
        </div>
      ) : null}

      {constraints ? (
        <div className="grid gap-8 lg:grid-cols-[1.2fr_0.8fr]">
          <form
            className="space-y-5"
            onSubmit={(event) => {
              event.preventDefault();
              void apply();
            }}
          >
            <div>
              <h3 className="text-base">Ajustar esta sala</h3>
              <p className="muted mt-1">
                Mudou o tempo, a lotação, o barulho ou os recursos? O plano é
                refeito para a sala nova.
              </p>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <label className="field-label">
                Duração da aula (min)
                <input
                  type="number"
                  min={15}
                  max={180}
                  value={draft?.duration_minutes ?? 50}
                  onChange={(event) =>
                    setDraft((current) =>
                      current
                        ? {
                            ...current,
                            duration_minutes: Number(event.target.value),
                          }
                        : current,
                    )
                  }
                  className="field"
                />
              </label>
              <label className="field-label">
                Alunos na sala
                <input
                  type="number"
                  min={1}
                  max={60}
                  value={draft?.student_count ?? 38}
                  onChange={(event) =>
                    setDraft((current) =>
                      current
                        ? { ...current, student_count: Number(event.target.value) }
                        : current,
                    )
                  }
                  className="field"
                />
              </label>
              <label className="field-label">
                Barulho
                <select
                  value={draft?.noise_level ?? "high"}
                  onChange={(event) =>
                    setDraft((current) =>
                      current
                        ? {
                            ...current,
                            noise_level: event.target.value as NoiseLevel,
                          }
                        : current,
                    )
                  }
                  className="field"
                >
                  {NOISE_OPTIONS.map((option) => (
                    <option key={option} value={option}>
                      {NOISE_LABELS[option]}
                    </option>
                  ))}
                </select>
              </label>
            </div>

            <fieldset>
              <legend className="field-label">O que a sala tem</legend>
              <div className="mt-1 grid gap-x-6 sm:grid-cols-2">
                {RESOURCE_OPTIONS.map((option) => (
                  <label
                    key={option}
                    className="flex min-h-11 cursor-pointer items-center gap-3"
                  >
                    <input
                      type="checkbox"
                      checked={draft?.available_resources.includes(option) ?? false}
                      onChange={() => toggleResource(option)}
                      className="h-5 w-5"
                    />
                    {RESOURCE_LABELS[option]}
                  </label>
                ))}
                <label className="flex min-h-11 cursor-pointer items-center gap-3">
                  <input
                    type="checkbox"
                    checked={draft?.teaching_assistant_present ?? false}
                    onChange={(event) =>
                      setDraft((current) =>
                        current
                          ? {
                              ...current,
                              teaching_assistant_present: event.target.checked,
                            }
                          : current,
                      )
                    }
                    className="h-5 w-5"
                  />
                  Assistente ou professor de apoio
                </label>
              </div>
            </fieldset>

            <div className="flex flex-wrap items-center gap-3">
              <Button type="submit" disabled={!dirty} isLoading={saving}>
                Salvar ajustes da sala
              </Button>
              {dirty ? (
                <Button
                  variant="ghost"
                  disabled={saving}
                  onClick={() => setDraft(editable(constraints.classroom))}
                >
                  Desfazer
                </Button>
              ) : null}
              {dirty ? (
                <span className="text-sm font-bold text-hi-deep" role="status">
                  Ajustes ainda não salvos.
                </span>
              ) : null}
            </div>
          </form>

          <div className="self-start border-l-[3px] border-mark pl-4">
            <h3 className="text-base">O que esta sala não permite</h3>
            <p className="muted mt-1">
              Nenhuma sugestão do plano pode pedir o que está nesta lista.
            </p>
            <div className="mt-3">
              <RoomLimits rules={constraints.active_rules} loading={loadingConstraints} />
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
