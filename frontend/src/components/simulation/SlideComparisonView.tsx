"use client";

import type { SimulationRecord } from "../../lib/api";
import type { FrictionQuote } from "./SlideRiskColumn";
import type { JudgeSynthesisOutput } from "../../types/domain";
import { AdaptationCard } from "./AdaptationCard";
import { RejectedIdeasBox } from "./RejectedIdeasBox";
import { SlideRiskColumn } from "./SlideRiskColumn";

export function SlideComparisonView({
  plan,
  feedback,
}: {
  plan: JudgeSynthesisOutput;
  feedback: SimulationRecord["parallel_feedback"];
}) {
  const quotesByPage = new Map<number, FrictionQuote[]>();
  for (const student of feedback?.students ?? []) {
    for (const point of student.friction_points) {
      if (!point.internal_monologue_quote) continue;
      const list = quotesByPage.get(point.page_index) ?? [];
      list.push({
        pseudonym: student.pseudonym,
        quote: point.internal_monologue_quote,
        barrier: point.barrier_category,
      });
      quotesByPage.set(point.page_index, list);
    }
  }

  if (!plan.page_by_page_plan.length) {
    return (
      <p className="surface muted">
        Nenhum bloqueio por página foi registrado. O plano consolidado segue na
        aba ao lado.
      </p>
    );
  }

  return (
    <div className="space-y-4">
      <p className="muted">
        Cada página é comparada com o que o gêmeo digital viveu. A coluna da
        direita é o plano que o professor executa.
      </p>
      {[...plan.page_by_page_plan]
        .sort((a, b) => a.page_index - b.page_index)
        .map((page) => (
          <article
            key={page.page_index}
            className="grid gap-3 lg:grid-cols-2"
            aria-label={`Página ${page.page_index}`}
          >
            <SlideRiskColumn
              page={page}
              quotes={quotesByPage.get(page.page_index) ?? []}
            />
            <div className="space-y-3 rounded-card border border-emerald-200 bg-white p-4">
              <div>
                <h3 className="text-base">Plano para a página {page.page_index}</h3>
                <p className="mt-1 text-sm text-slate-800">
                  {page.adapted_plan_for_page}
                </p>
              </div>
              {page.micro_adaptations.length ? (
                <div className="space-y-2">
                  <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-600">
                    Micro-adaptações
                  </h4>
                  {page.micro_adaptations.map((adaptation) => (
                    <AdaptationCard key={adaptation.id} adaptation={adaptation} />
                  ))}
                </div>
              ) : null}
              {page.assumptions.length ? (
                <div className="rounded-card border border-slate-200 bg-slate-50 p-2 text-sm text-slate-700">
                  <p className="font-semibold">Premissas do Juiz</p>
                  <ul className="mt-1 list-disc space-y-1 pl-5">
                    {page.assumptions.map((assumption) => (
                      <li key={assumption}>{assumption}</li>
                    ))}
                  </ul>
                </div>
              ) : null}
            </div>
          </article>
        ))}
      <RejectedIdeasBox ideas={plan.rejected_utopian_ideas} />
    </div>
  );
}
