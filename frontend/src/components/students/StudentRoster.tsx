"use client";

import { Plus, RefreshCw, UsersRound } from "lucide-react";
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
  return "Não foi possível carregar os alunos.";
}

export function StudentRoster({
  classroomId,
  selectedIds,
  onToggle,
  onSelectMany,
  onSaved,
}: {
  classroomId: string | null;
  selectedIds: string[];
  onToggle: (id: string) => void;
  onSelectMany: (ids: string[]) => void;
  onSaved: (student: StudentProfile) => void;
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
        <div>
          <h3 className="flex items-center gap-2 text-base">
            <UsersRound aria-hidden="true" className="h-5 w-5 text-indigo-700" />
            Alunos na simulação
          </h3>
          <p className="muted mt-1" aria-live="polite">
            {selectedIds.length} de {students.length} selecionado
            {selectedIds.length === 1 ? "" : "s"} para participar.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            size="sm"
            variant="secondary"
            onClick={() => setAttempt((value) => value + 1)}
            icon={<RefreshCw aria-hidden="true" className="h-4 w-4" />}
            disabled={loading}
          >
            Atualizar
          </Button>
          <Button
            onClick={() => setWizardOpen(true)}
            disabled={!classroomId}
            icon={<Plus aria-hidden="true" className="h-4 w-4" />}
          >
            Adicionar aluno (demo ao vivo)
          </Button>
        </div>
      </div>

      {error ? (
        <div
          role="alert"
          className="flex flex-wrap items-center justify-between gap-3 rounded-card border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-950"
        >
          <span>{error}</span>
          <Button
            size="sm"
            variant="secondary"
            onClick={() => setAttempt((value) => value + 1)}
          >
            Tentar novamente
          </Button>
        </div>
      ) : null}

      {loading ? (
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3" aria-busy="true">
          {[0, 1, 2].map((item) => (
            <Skeleton key={item} className="h-56" />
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
        <div className="surface text-center">
          <p className="font-semibold text-slate-900">
            Nenhum aluno nesta sala ainda.
          </p>
          <p className="muted mt-1">
            Adicione um aluno com a observação fictícia ou comece pelos perfis
            compartilhados.
          </p>
          <Button
            className="mt-3"
            onClick={() => setWizardOpen(true)}
            disabled={!classroomId}
          >
            Adicionar o primeiro aluno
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
