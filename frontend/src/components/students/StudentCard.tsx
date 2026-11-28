"use client";

import { useId } from "react";

import { cn } from "../../lib/cn";
import { DIFFICULTY_LABELS, studentName } from "../../lib/labels";
import type { StudentProfile } from "../../types/domain";

/**
 * Um aluno acompanhado. Mostra onde ele costuma travar, com a intensidade de
 * cada lacuna; não resume o aluno em um rótulo de risco (Spec 06, §12).
 */
export function StudentCard({
  student,
  selected,
  onToggle,
}: {
  student: StudentProfile;
  selected: boolean;
  onToggle: () => void;
}) {
  const id = useId();
  const gaps = student.gap_map.error_patterns.slice(0, 2);
  const mastered = student.gap_map.mastered_skills[0];

  return (
    <article
      className={cn(
        "flex h-full flex-col rounded-card border bg-sheet p-4 transition-colors",
        selected ? "border-board" : "border-line",
      )}
    >
      <label htmlFor={id} className="flex min-h-11 cursor-pointer items-start gap-3">
        <input
          id={id}
          type="checkbox"
          checked={selected}
          onChange={onToggle}
          className="mt-1 h-5 w-5 shrink-0"
        />
        <span>
          <span className="block font-bold text-ink">
            {studentName(student.pseudonym)}
            <span className="sr-only">
              {selected ? ", participa do teste" : ", fora do teste"}
            </span>
          </span>
          <span className="block text-sm text-ink-soft">{student.cognitive_profile}</span>
        </span>
      </label>

      <div className="mt-3 flex-1 text-sm">
        <h4 className="text-sm">Onde costuma travar</h4>
        {gaps.length ? (
          <ul className="mt-1 space-y-1">
            {gaps.map((gap) => (
              <li key={gap.topic}>
                {gap.topic}
                <span className="text-ink-soft">
                  {" "}
                  (dificuldade {DIFFICULTY_LABELS[gap.severity] ?? "média"})
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-1 text-ink-soft">Nenhuma lacuna registrada ainda.</p>
        )}
        {mastered ? (
          <p className="mt-2">
            <span className="font-bold text-board">Já domina: </span>
            {mastered}
          </p>
        ) : null}
      </div>

      <p className="mt-3 text-xs text-ink-soft">
        {student.is_preset ? "Perfil de exemplo" : "Adicionado por você"}
      </p>
    </article>
  );
}
