"use client";

import {
  AlertTriangle,
  CheckCircle2,
  CircleDot,
  MessageSquareQuote,
} from "lucide-react";

import { BARRIER_LABELS, RISK_LABELS } from "../../lib/labels";
import type { PageJudgeSummary } from "../../types/domain";
import { Badge } from "../ui/Badge";

const RISK = {
  HIGH: { tone: "danger" as const, Icon: AlertTriangle },
  MEDIUM: { tone: "warning" as const, Icon: CircleDot },
  LOW: { tone: "success" as const, Icon: CheckCircle2 },
};

export interface FrictionQuote {
  pseudonym: string;
  quote: string;
  barrier: string;
}

export function SlideRiskColumn({
  page,
  quotes,
}: {
  page: PageJudgeSummary;
  quotes: FrictionQuote[];
}) {
  const risk = RISK[page.risk_level] ?? RISK.MEDIUM;
  const Icon = risk.Icon;

  return (
    <div className="space-y-3 rounded-card border border-slate-200 bg-slate-50 p-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base">Página {page.page_index}</h3>
        <Badge
          tone={risk.tone}
          icon={<Icon aria-hidden="true" className="h-4 w-4" />}
        >
          Risco {RISK_LABELS[page.risk_level] ?? page.risk_level}
        </Badge>
      </div>

      <div>
        <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-600">
          Trecho do material
        </h4>
        <p className="mt-1 rounded-card bg-white p-2 text-sm italic text-slate-800">
          “{page.original_excerpt || "Página sem texto selecionável."}”
        </p>
      </div>

      <div>
        <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-600">
          Alunos em risco
        </h4>
        {page.blocked_students.length ? (
          <ul className="mt-1 flex flex-wrap gap-1.5">
            {page.blocked_students.map((student) => (
              <li key={student}>
                <Badge tone="warning">{student}</Badge>
              </li>
            ))}
          </ul>
        ) : (
          <p className="muted mt-1">Nenhum bloqueio individual previsto.</p>
        )}
      </div>

      <div>
        <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-600">
          <MessageSquareQuote aria-hidden="true" className="h-3.5 w-3.5" />
          Monólogo do gêmeo
        </h4>
        {quotes.length ? (
          <ul className="mt-1 space-y-2">
            {quotes.map((item) => (
              <li key={`${item.pseudonym}-${item.quote}`}>
                <blockquote className="rounded-card border-l-4 border-indigo-400 bg-white p-2 text-sm text-slate-800">
                  <p>“{item.quote}”</p>
                  <footer className="mt-1 text-xs text-slate-600">
                    {item.pseudonym} ·{" "}
                    {BARRIER_LABELS[item.barrier] ?? item.barrier}
                  </footer>
                </blockquote>
              </li>
            ))}
          </ul>
        ) : (
          <p className="muted mt-1">Sem travamento relatado nesta página.</p>
        )}
      </div>
    </div>
  );
}
