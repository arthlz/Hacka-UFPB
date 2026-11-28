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
import {
  ClassroomPresetToggle,
  SCENARIO_A,
} from "./ClassroomPresetToggle";
import { ConstraintsBadges } from "./ConstraintsBadges";
import type {
  ClassroomContext,
  ClassroomResource,
  NoiseLevel,
} from "../../types/domain";

const RESOURCE_OPTIONS: Array<{ value: ClassroomResource; label: string }> = [
  { value: "whiteboard", label: "Quadro branco" },
  { value: "printed_handouts", label: "Material impresso" },
  { value: "projector", label: "Projetor" },
  { value: "internet", label: "Internet" },
  { value: "individual_tablets", label: "Tablets individuais" },
  { value: "audio_system", label: "Caixa de som" },
];

const NOISE_OPTIONS: Array<{ value: NoiseLevel; label: string }> = [
  { value: "low", label: "Baixo" },
  { value: "moderate", label: "Moderado" },
  { value: "high", label: "Alto" },
];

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
  return "Não foi possível falar com a API local.";
}

export function ContextConfigurator({
  classroomId,
  onSelect,
  onFingerprint,
}: {
  classroomId: string | null;
  onSelect: (id: string, fingerprint?: string | null) => void;
  onFingerprint: (fingerprint: string | null) => void;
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
          classrooms.find((room) => room.id === SCENARIO_A) ?? classrooms[0];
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
      push("Restrições da sala atualizadas.", "success");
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
    <div className="space-y-5">
      {loadingList ? (
        <div className="grid gap-3 md:grid-cols-2" aria-busy="true">
          <Skeleton className="h-32" />
          <Skeleton className="h-32" />
        </div>
      ) : (
        <ClassroomPresetToggle
          classrooms={classrooms}
          selectedId={classroomId}
          onSelect={(id) => onSelect(id)}
          disabled={saving}
        />
      )}

      {error ? (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 rounded-card border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-900"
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
            Tentar novamente
          </Button>
        </div>
      ) : null}

      {loadingConstraints && !constraints ? (
        <div className="space-y-2" aria-busy="true">
          <Skeleton className="h-8 w-64 rounded-badge" />
          <Skeleton className="h-8 w-full max-w-xl rounded-badge" />
        </div>
      ) : null}

      {constraints ? (
        <div className="grid gap-5 lg:grid-cols-[1.1fr_0.9fr]">
          <form
            className="surface space-y-4"
            onSubmit={(event) => {
              event.preventDefault();
              void apply();
            }}
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h3 className="text-base">Ajustes finos da sala</h3>
                <p className="muted">
                  Alterar tempo, lotação, ruído ou recursos muda o fingerprint e
                  as regras do Juiz.
                </p>
              </div>
              {dirty ? (
                <span className="rounded-badge bg-amber-50 px-2 py-1 text-xs font-semibold text-amber-900">
                  Ajustes não aplicados
                </span>
              ) : null}
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <label className="block text-sm font-semibold text-slate-800">
                Duração (min)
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
                  className="mt-1 min-h-11 w-full rounded-card border border-slate-300 px-3 py-2 font-normal"
                />
              </label>
              <label className="block text-sm font-semibold text-slate-800">
                Lotação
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
                  className="mt-1 min-h-11 w-full rounded-card border border-slate-300 px-3 py-2 font-normal"
                />
              </label>
              <label className="block text-sm font-semibold text-slate-800">
                Ruído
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
                  className="mt-1 min-h-11 w-full rounded-card border border-slate-300 bg-white px-3 py-2 font-normal"
                >
                  {NOISE_OPTIONS.map((option) => (
                    <option key={option.value} value={option.value}>
                      {option.label}
                    </option>
                  ))}
                </select>
              </label>
              <label className="flex min-h-11 items-center gap-2 self-end text-sm font-semibold text-slate-800">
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
                  className="h-5 w-5 rounded border-slate-300"
                />
                Assistente presente
              </label>
            </div>

            <fieldset>
              <legend className="text-sm font-semibold text-slate-800">
                Recursos disponíveis
              </legend>
              <div className="mt-2 grid gap-2 sm:grid-cols-2">
                {RESOURCE_OPTIONS.map((option) => (
                  <label
                    key={option.value}
                    className="flex min-h-10 items-center gap-2 rounded-card border border-slate-200 px-3 py-2 text-sm"
                  >
                    <input
                      type="checkbox"
                      checked={
                        draft?.available_resources.includes(option.value) ?? false
                      }
                      onChange={() => toggleResource(option.value)}
                      className="h-4 w-4 rounded border-slate-300"
                    />
                    {option.label}
                  </label>
                ))}
              </div>
            </fieldset>

            <div className="flex flex-wrap gap-2">
              <Button type="submit" disabled={!dirty} isLoading={saving}>
                Aplicar ajustes
              </Button>
              <Button
                variant="ghost"
                disabled={!dirty || saving}
                onClick={() => setDraft(editable(constraints.classroom))}
              >
                Descartar mudanças
              </Button>
            </div>
          </form>

          <div className="surface">
            <h3 className="text-base">{constraints.classroom.name}</h3>
            <p className="muted mt-1">
              {constraints.classroom.grade_level} ·{" "}
              {constraints.classroom.subject} ·{" "}
              {constraints.classroom.duration_minutes} min ·{" "}
              {constraints.classroom.student_count} alunos
            </p>
            <div className="mt-4">
              <ConstraintsBadges
                rules={constraints.active_rules}
                fingerprint={constraints.constraint_fingerprint}
                loading={loadingConstraints}
              />
            </div>
            <p className="muted mt-4">
              As regras são derivadas no backend. O fingerprint muda quando
              tempo, lotação, ruído, recursos ou assistente mudam — e não muda
              com nome ou observações.
            </p>
          </div>
        </div>
      ) : null}
    </div>
  );
}
