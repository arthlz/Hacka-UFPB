"use client";

import { AlertTriangle, ClipboardCopy, Download } from "lucide-react";
import { useState } from "react";

import { exportMarkdown, downloadText, ApiRequestError } from "../../lib/api";
import { parseTimeline } from "../../lib/plan";
import type { JudgeSynthesisOutput } from "../../types/domain";
import { Button } from "../ui/Button";
import { useToast } from "../ui/Toast";

/** Aba "Roteiro da aula": o plano minuto a minuto, para copiar, baixar ou imprimir. */
export function ConsolidatedPlanTab({
  plan,
  durationMinutes,
  simulationId,
  titles,
  bncc,
}: {
  plan: JudgeSynthesisOutput;
  durationMinutes: number;
  simulationId: string;
  titles: Map<number, string | null>;
  bncc?: string | null;
}) {
  const { push } = useToast();
  const [exporting, setExporting] = useState(false);
  const { slots, notes } = parseTimeline(plan.consolidated_lesson_plan);
  const overBudget = plan.plan_total_minutes > durationMinutes;

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(plan.consolidated_lesson_plan);
      push("Roteiro copiado.", "success");
    } catch {
      push("O navegador bloqueou a cópia. Selecione o texto e copie à mão.", "danger");
    }
  };

  const exportFile = async () => {
    setExporting(true);
    try {
      const markdown = await exportMarkdown(simulationId);
      downloadText(`roteiro-${simulationId}.md`, markdown, "text/markdown;charset=utf-8");
      push("Roteiro baixado.", "success");
    } catch (error) {
      push(
        error instanceof ApiRequestError
          ? error.message
          : "Não foi possível baixar o roteiro. Tente de novo.",
        "danger",
      );
    } finally {
      setExporting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="text-base">
          O roteiro ocupa <strong>{plan.plan_total_minutes} min</strong> de uma aula
          de {durationMinutes} min.
        </p>
        <div className="flex flex-wrap gap-2 print:hidden">
          <Button
            size="sm"
            variant="secondary"
            onClick={() => void copy()}
            icon={<ClipboardCopy aria-hidden="true" className="h-4 w-4" />}
          >
            Copiar roteiro
          </Button>
          <Button
            size="sm"
            variant="secondary"
            onClick={() => void exportFile()}
            isLoading={exporting}
            icon={<Download aria-hidden="true" className="h-4 w-4" />}
          >
            Baixar roteiro
          </Button>
        </div>
      </div>

      {overBudget ? (
        <div role="alert" className="notice notice-error flex items-start gap-2">
          <AlertTriangle aria-hidden="true" className="mt-0.5 h-5 w-5 shrink-0" />
          <p>
            <strong>O roteiro não cabe na aula.</strong> São{" "}
            {plan.plan_total_minutes} min previstos para {durationMinutes} min
            disponíveis. Corte uma atividade ou leve o fechamento para a próxima
            aula.
          </p>
        </div>
      ) : null}

      {slots.length ? (
        <ol className="divide-y divide-line border-y-2 border-ink">
          {slots.map((slot) => (
            <li key={`${slot.page}-${slot.start}`} className="grid gap-x-6 gap-y-1 py-3 sm:grid-cols-[10rem_1fr]">
              <span className="whitespace-nowrap font-display text-lg font-bold tabular-nums">
                {slot.start} a {slot.end} min
              </span>
              <div>
                <p className="font-bold">
                  Página {slot.page}
                  {titles.get(slot.page) ? `, ${titles.get(slot.page)}` : ""}
                </p>
                <p>{slot.summary}</p>
              </div>
            </li>
          ))}
        </ol>
      ) : (
        <div className="surface whitespace-pre-wrap">{plan.consolidated_lesson_plan}</div>
      )}

      {notes.map((note) => (
        <p key={note} className="max-w-3xl">
          {note.replace("pelo Agente Turma", "para a turma")}
        </p>
      ))}

      {bncc ? (
        <p className="max-w-3xl">
          <strong>BNCC: </strong>
          {bncc}
        </p>
      ) : null}
    </div>
  );
}
