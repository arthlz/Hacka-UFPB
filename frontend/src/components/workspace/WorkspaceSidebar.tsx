"use client";

import { Check, Lock, Plus } from "lucide-react";

import { cn } from "../../lib/cn";
import { Wordmark } from "../SiteHeader";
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
        "btn block w-full rounded-control px-3 py-2 text-left",
        selected ? "bg-white/10" : "hover:bg-white/[0.06]",
      )}
    >
      <span className="block font-semibold leading-snug">
        {roomShortName(turma.name)}
      </span>
      <span className="block text-sm text-white/60">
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
          <ol className="mb-2 ml-4 mt-1 space-y-1 border-l border-white/15 pl-3" aria-label="Etapas da turma">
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
                      "btn flex w-full items-start gap-2.5 rounded-control px-2 py-1.5 text-left",
                      current && "bg-white text-board-night",
                      !current && !item.locked && "hover:bg-white/10",
                      item.locked && "cursor-not-allowed text-white/65",
                    )}
                  >
                    <span
                      aria-hidden="true"
                      className={cn(
                        "mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full border-[1.5px] text-xs font-semibold tabular-nums",
                        current ? "border-board-night" : "border-white/50",
                        item.done && !current && "border-hi bg-hi text-board-night",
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
                      <span className="block font-semibold leading-snug">{item.label}</span>
                      <span className={cn("block text-sm", current ? "text-ink-soft" : "text-white/60")}>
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
    <aside className="on-board bg-board-night text-white print:hidden lg:sticky lg:top-0 lg:h-screen lg:overflow-y-auto">
      <div className="flex h-full flex-col gap-7 px-4 py-5">
        <Wordmark tone="light" />

        <nav aria-label="Turmas" className="space-y-5">
          <div>
            <h2 className="px-3 font-sans text-sm font-medium text-white/60">Suas turmas</h2>
            {own.length ? (
              <ul className="mt-2 space-y-1">{own.map(renderTurma)}</ul>
            ) : (
              <p className="mt-2 px-3 text-sm text-white/60">Nenhuma turma cadastrada ainda.</p>
            )}
            <button
              type="button"
              aria-current={creating ? "true" : undefined}
              onClick={onCreate}
              className={cn(
                "btn mt-3 inline-flex min-h-11 w-full items-center justify-center gap-2 rounded-control border px-3 font-semibold",
                creating
                  ? "border-hi bg-hi text-board-night"
                  : "border-white/25 hover:border-white/60 hover:bg-white/10",
              )}
            >
              <Plus aria-hidden="true" className="h-5 w-5" />
              Cadastrar nova turma
            </button>
          </div>

          {presets.length ? (
            <div>
              <h2 className="px-3 font-sans text-sm font-medium text-white/60">Turmas de exemplo</h2>
              <ul className="mt-2 space-y-1">{presets.map(renderTurma)}</ul>
            </div>
          ) : null}
        </nav>
      </div>
    </aside>
  );
}
