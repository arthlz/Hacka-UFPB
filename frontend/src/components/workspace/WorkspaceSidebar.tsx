"use client";

import { Check, Lock, Plus } from "lucide-react";
import Link from "next/link";

import { cn } from "../../lib/cn";
import { joinList, roomShortName } from "../../lib/labels";
import type { ClassroomContext } from "../../types/domain";

export type WorkspaceStep = "sala" | "alunos" | "plano" | "avaliar";

export interface TurmaProgress {
  roomReady: boolean;
  studentCount: number;
  /** O plano da orquestração já foi gerado para esta turma. */
  planGenerated: boolean;
  /** O que ainda falta para liberar o plano e a avaliação, em palavras do professor. */
  missing: string[];
}

function TurmaButton({
  turma,
  selected,
  onSelect,
}: {
  turma: ClassroomContext;
  selected: boolean;
  onSelect: () => void;
}) {
  return (
    <button
      type="button"
      aria-current={selected ? "true" : undefined}
      onClick={onSelect}
      className={cn(
        "block w-full rounded-control border-l-4 px-3 py-2 text-left transition-colors",
        selected
          ? "border-hi bg-white/10"
          : "border-transparent hover:bg-white/5",
      )}
    >
      <span className="block font-display text-lg font-bold leading-tight">
        {roomShortName(turma.name)}
      </span>
      <span className="block text-sm text-white/75">
        {turma.grade_level}, {turma.subject}
      </span>
    </button>
  );
}

/** Barra lateral: as turmas do professor e, na turma aberta, as quatro etapas em ordem. */
export function WorkspaceSidebar({
  own,
  presets,
  selectedId,
  step,
  progress,
  creating,
  onSelect,
  onStep,
  onCreate,
}: {
  own: ClassroomContext[];
  presets: ClassroomContext[];
  selectedId: string | null;
  step: WorkspaceStep;
  progress: TurmaProgress | null;
  creating: boolean;
  onSelect: (id: string) => void;
  onStep: (step: WorkspaceStep) => void;
  onCreate: () => void;
}) {
  const locked = Boolean(progress && progress.missing.length > 0);
  const steps: Array<{
    id: WorkspaceStep;
    label: string;
    done: boolean;
    hint: string;
    locked?: boolean;
  }> = progress
    ? [
        {
          id: "sala",
          label: "Contexto da sala",
          done: progress.roomReady,
          hint: progress.roomReady ? "Sala salva" : "Falta revisar e salvar",
        },
        {
          id: "alunos",
          label: "Alunos",
          done: progress.studentCount > 0,
          hint:
            progress.studentCount === 0
              ? "Nenhum aluno cadastrado"
              : progress.studentCount === 1
                ? "1 aluno acompanhado"
                : `${progress.studentCount} alunos acompanhados`,
        },
        {
          id: "plano",
          label: "Criar plano de aula",
          done: progress.planGenerated,
          locked,
          hint: locked
            ? `Falta ${joinList(progress.missing)}`
            : progress.planGenerated
              ? "Plano gerado"
              : "Gere com os agentes",
        },
        {
          id: "avaliar",
          label: "Avaliação da aula",
          done: false,
          locked,
          hint: locked
            ? `Falta ${joinList(progress.missing)}`
            : progress.planGenerated
              ? "Com o plano gerado ou um PDF"
              : "Com um PDF seu",
        },
      ]
    : [];

  const renderTurma = (turma: ClassroomContext) => {
    const selected = turma.id === selectedId && !creating;
    return (
      <li key={turma.id}>
        <TurmaButton turma={turma} selected={selected} onSelect={() => onSelect(turma.id)} />
        {selected && progress ? (
          <ol className="mb-2 ml-4 mt-1 space-y-1 border-l border-white/25 pl-3" aria-label="Etapas da turma">
            {steps.map((item, index) => {
              const current = item.id === step;
              return (
                <li key={item.id}>
                  <button
                    type="button"
                    aria-current={current ? "step" : undefined}
                    aria-disabled={item.locked || undefined}
                    onClick={() => {
                      if (!item.locked) onStep(item.id);
                    }}
                    className={cn(
                      "flex w-full items-start gap-2.5 rounded-control px-2 py-1.5 text-left transition-colors",
                      current && "bg-white text-board-deep",
                      !current && !item.locked && "hover:bg-white/10",
                      item.locked && "cursor-not-allowed text-white/65",
                    )}
                  >
                    <span
                      aria-hidden="true"
                      className={cn(
                        "mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border-2 text-sm font-bold tabular-nums",
                        current ? "border-board-deep" : "border-current",
                        item.done && !current && "border-hi bg-hi text-board-deep",
                      )}
                    >
                      {item.locked ? (
                        <Lock className="h-3 w-3" strokeWidth={3} />
                      ) : item.done ? (
                        <Check className="h-3.5 w-3.5" strokeWidth={3.5} />
                      ) : (
                        index + 1
                      )}
                    </span>
                    <span className="min-w-0">
                      <span className="block font-bold leading-snug">{item.label}</span>
                      <span className={cn("block text-sm", current ? "text-ink-soft" : "text-white/75")}>
                        {item.hint}
                        {item.locked ? <span className="sr-only"> (etapa bloqueada)</span> : null}
                      </span>
                    </span>
                  </button>
                </li>
              );
            })}
          </ol>
        ) : null}
      </li>
    );
  };

  return (
    <aside className="on-board bg-board-deep text-white print:hidden lg:sticky lg:top-0 lg:h-screen lg:overflow-y-auto">
      <div className="flex h-full flex-col gap-6 px-4 py-5">
        <Link
          href="/"
          className="inline-flex items-center gap-2.5 font-display text-lg font-bold leading-none text-white no-underline"
        >
          <span aria-hidden="true" className="flex h-7 items-end gap-[3px]">
            <span className="h-3 w-[3px] bg-white" />
            <span className="h-5 w-[3px] bg-white" />
            <span className="h-7 w-[3px] rotate-[14deg] rounded-full bg-hi" />
            <span className="h-5 w-[3px] bg-white" />
            <span className="h-3 w-[3px] bg-white" />
          </span>
          Isaila
        </Link>

        <nav aria-label="Turmas" className="space-y-5">
          <div>
            <h2 className="px-3 font-sans text-sm font-bold text-white/75">Suas turmas</h2>
            {own.length ? (
              <ul className="mt-2 space-y-1">{own.map(renderTurma)}</ul>
            ) : (
              <p className="mt-2 px-3 text-sm text-white/75">Nenhuma turma cadastrada ainda.</p>
            )}
            <button
              type="button"
              aria-current={creating ? "true" : undefined}
              onClick={onCreate}
              className={cn(
                "mt-3 inline-flex min-h-11 w-full items-center justify-center gap-2 rounded-control border-2 px-3 font-bold transition-colors",
                creating
                  ? "border-hi bg-hi text-board-deep"
                  : "border-white/60 hover:border-white hover:bg-white/10",
              )}
            >
              <Plus aria-hidden="true" className="h-5 w-5" />
              Cadastrar nova turma
            </button>
          </div>

          {presets.length ? (
            <div>
              <h2 className="px-3 font-sans text-sm font-bold text-white/75">Turmas de exemplo</h2>
              <ul className="mt-2 space-y-1">{presets.map(renderTurma)}</ul>
            </div>
          ) : null}
        </nav>
      </div>
    </aside>
  );
}
