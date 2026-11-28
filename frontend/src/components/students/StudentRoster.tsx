"use client";

import { Plus } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";

import {
  ApiRequestError,
  fetchStudents,
} from "../../lib/api";
import type { StudentProfile } from "../../types/domain";
import { Button } from "../ui/Button";
import { Skeleton } from "../ui/Skeleton";
import { StudentCard } from "./StudentCard";
import { StudentWizardModal } from "./StudentWizardModal";

function messageOf(error: unknown): string {
  if (error instanceof ApiRequestError) return error.message;
  return "Não foi possível carregar os alunos. Tente de novo.";
}

export function StudentRoster({
  classroomId,
  selectedIds,
  onToggle,
  onSelectMany,
  onSaved,
  onLoaded,
}: {
  classroomId: string | null;
  selectedIds: string[];
  onToggle: (id: string) => void;
  onSelectMany: (ids: string[]) => void;
  onSaved: (student: StudentProfile) => void;
  /** Avisa a página sobre a lista carregada, para a frase de preparação. */
  onLoaded?: (students: StudentProfile[]) => void;
}) {
  const [students, setStudents] = useState<StudentProfile[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [wizardOpen, setWizardOpen] = useState(false);
  const [attempt, setAttempt] = useState(0);
  const autoSelectedFor = useRef<string | null>(null);

  const load = useCallback(async () => {
    if (!classroomId) {
      setStudents([]);
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const response = await fetchStudents(classroomId);
      setStudents(response.items);
    } catch (cause) {
      setError(messageOf(cause));
    } finally {
      setLoading(false);
    }
  }, [classroomId]);

  useEffect(() => {
    void load();
  }, [load, attempt]);

  useEffect(() => {
    if (!classroomId || loading || !students.length) return;
    if (autoSelectedFor.current === classroomId) return;
    autoSelectedFor.current = classroomId;
    if (selectedIds.length === 0) onSelectMany(students.map((student) => student.id));
  }, [classroomId, loading, students, selectedIds.length, onSelectMany]);

  useEffect(() => {
    onLoaded?.(students);
  }, [students, onLoaded]);

  const handleSaved = (student: StudentProfile) => {
    setStudents((previous) =>
      previous.some((item) => item.id === student.id)
        ? previous
        : [...previous, student],
    );
    if (!selectedIds.includes(student.id)) {
      onSelectMany([...selectedIds, student.id]);
    }
    onSaved(student);
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-base" aria-live="polite">
          {students.length
            ? `${selectedIds.length} de ${students.length} ${
                selectedIds.length === 1 ? "participa" : "participam"
              } do teste. Desmarque quem não deve entrar.`
            : "Os alunos acompanhados leem a aula no teste, cada um com as próprias lacunas."}
        </p>
        <Button
          variant="secondary"
          onClick={() => setWizardOpen(true)}
          disabled={!classroomId}
          icon={<Plus aria-hidden="true" className="h-4 w-4" />}
        >
          Adicionar aluno
        </Button>
      </div>

      {error ? (
        <div
          role="alert"
          className="notice notice-error flex flex-wrap items-center justify-between gap-3"
        >
          <span>{error}</span>
          <Button
            size="sm"
            variant="secondary"
            onClick={() => setAttempt((value) => value + 1)}
          >
            Tentar de novo
          </Button>
        </div>
      ) : null}

      {loading ? (
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3" aria-busy="true">
          {[0, 1, 2].map((item) => (
            <Skeleton key={item} className="h-44" />
          ))}
        </div>
      ) : students.length ? (
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {students.map((student) => (
            <StudentCard
              key={student.id}
              student={student}
              selected={selectedIds.includes(student.id)}
              onToggle={() => onToggle(student.id)}
            />
          ))}
        </div>
      ) : !error ? (
        <div className="rounded-card border border-dashed border-line-strong p-6">
          <p className="font-bold">Nenhum aluno acompanhado nesta sala ainda.</p>
          <p className="muted mt-1">
            Adicione um aluno com uma prova corrigida ou com o que você observa em
            sala. O nome dele é retirado antes de qualquer IA ler.
          </p>
          <Button
            className="mt-4"
            onClick={() => setWizardOpen(true)}
            disabled={!classroomId}
          >
            Adicionar aluno
          </Button>
        </div>
      ) : null}

      <StudentWizardModal
        open={wizardOpen}
        classroomId={classroomId}
        onClose={() => setWizardOpen(false)}
        onSaved={handleSaved}
      />
    </div>
  );
}
