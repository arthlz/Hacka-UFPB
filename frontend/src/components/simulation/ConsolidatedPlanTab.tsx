"use client";

import {
  AlertTriangle,
  ClipboardCopy,
  Download,
  ListOrdered,
} from "lucide-react";
import { useState } from "react";

import { exportMarkdown, downloadText, ApiRequestError } from "../../lib/api";
import type { JudgeSynthesisOutput } from "../../types/domain";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";
import { useToast } from "../ui/Toast";

interface TimelineItem {
  page: number;
  duration: number;
  title: string;
  start: number;
  end: number;
}

function timeline(plan: JudgeSynthesisOutput): TimelineItem[] {
  let cursor = 0;
  const items: TimelineItem[] = [];
  for (const line of plan.consolidated_lesson_plan.split("\n")) {
    const match = line.match(/^Página\s+(\d+)\s*\((\d+)\s*min\):\s*(.*)$/i);
    if (!match) continue;
    const duration = Number(match[2]);
    items.push({
      page: Number(match[1]),
      duration,
      title: match[3],
      start: cursor,
      end: cursor + duration,
    });
    cursor += duration;
  }
  return items;
}

export function ConsolidatedPlanTab({
  plan,
  durationMinutes,
  simulationId,
}: {
  plan: JudgeSynthesisOutput;
  durationMinutes: number;
  simulationId: string;
}) {
  const { push } = useToast();
  const [exporting, setExporting] = useState(false);
  const items = timeline(plan);
  const overBudget = plan.plan_total_minutes > durationMinutes;

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(plan.consolidated_lesson_plan);
      push("Roteiro copiado.", "success");
    } catch {
      push("Não foi possível copiar. Selecione o texto manualmente.", "danger");
    }
  };

  const exportFile = async () => {
    setExporting(true);
    try {
      const markdown = await exportMarkdown(simulationId);
      downloadText(`${simulationId}.md`, markdown, "text/markdown;charset=utf-8");
      push("Markdown exportado.", "success");
    } catch (error) {
      push(
        error instanceof ApiRequestError
          ? error.message
          : "Falha ao exportar o plano.",
        "danger",
      );
    } finally {
      setExporting(false);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="flex items-center gap-2 text-base">
            <ListOrdered aria-hidden="true" className="h-5 w-5 text-indigo-700" />
            Plano consolidado
          </h3>
          <p className="muted mt-1">
            {plan.plan_total_minutes} min previstos para uma aula de{" "}
            {durationMinutes} min.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            size="sm"
            variant="secondary"
            onClick={() => void copy()}
            icon={<ClipboardCopy aria-hidden="true" className="h-4 w-4" />}
          >
            Copiar
          </Button>
          <Button
            size="sm"
            variant="secondary"
            onClick={() => void exportFile()}
            isLoading={exporting}
            icon={<Download aria-hidden="true" className="h-4 w-4" />}
          >
            Exportar Markdown
          </Button>
        </div>
      </div>

      {overBudget ? (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-card border border-red-200 bg-red-50 p-3 text-sm text-red-950"
        >
          <AlertTriangle aria-hidden="true" className="mt-0.5 h-5 w-5 shrink-0" />
          <div>
            <p className="font-semibold">O plano estoura o tempo da aula.</p>
            <p>
              {plan.plan_total_minutes} min previstos contra{" "}
              {durationMinutes} min disponíveis. Corte uma atividade ou combine
              a sobra com o professor.
            </p>
          </div>
        </div>
      ) : null}

      {items.length ? (
        <ol className="space-y-2">
          {items.map((item) => (
            <li
              key={`${item.page}-${item.start}`}
              className="flex gap-3 rounded-card border border-slate-200 bg-white p-3"
            >
              <span className="w-24 shrink-0 rounded-badge bg-indigo-50 px-2 py-1 text-center text-xs font-semibold tabular-nums text-indigo-900">
                {item.start}–{item.end} min
              </span>
              <div>
                <p className="text-sm font-semibold text-slate-900">
                  Página {item.page} · {item.duration} min
                </p>
                <p className="text-sm text-slate-700">{item.title}</p>
              </div>
            </li>
          ))}
        </ol>
      ) : (
        <div className="whitespace-pre-wrap rounded-card border border-slate-200 bg-white p-4 text-sm text-slate-800">
          {plan.consolidated_lesson_plan}
        </div>
      )}

      <div className="flex flex-wrap gap-2">
        <Badge tone="success">
          {plan.hard_constraints_applied.length} constraints aplicadas
        </Badge>
        <Badge tone="info">
          Fingerprint {plan.context_fingerprint.slice(0, 12)}
        </Badge>
      </div>

      <p className="muted">{plan.disclaimer}</p>
    </div>
  );
}
