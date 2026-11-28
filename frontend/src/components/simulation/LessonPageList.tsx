"use client";

import { AlertTriangle, CheckCircle2, FileText } from "lucide-react";

import type { LessonPage } from "../../types/domain";
import { Badge } from "../ui/Badge";

export function LessonPageList({ pages }: { pages: LessonPage[] }) {
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="flex items-center gap-2 text-base">
          <FileText aria-hidden="true" className="h-5 w-5 text-indigo-700" />
          Páginas do material
        </h3>
        <Badge tone="neutral">{pages.length} páginas</Badge>
      </div>
      <ul className="space-y-2">
        {pages.map((page) => {
          const poor = page.text_quality === "POOR" || page.word_count < 10;
          return (
            <li
              key={page.page_index}
              className="rounded-card border border-slate-200 bg-white p-3"
            >
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <p className="text-sm font-semibold text-slate-900">
                    Página {page.page_index} — {page.title_guess || "sem título"}
                  </p>
                  <p className="muted mt-0.5">
                    {page.word_count} palavras · {page.extraction_method}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Badge tone={poor ? "danger" : "success"}>
                    {page.text_quality}
                  </Badge>
                  {page.has_dense_text ? (
                    <Badge tone="warning">Texto denso</Badge>
                  ) : null}
                  {page.has_exercises ? (
                    <Badge
                      tone="info"
                      icon={<CheckCircle2 aria-hidden="true" className="h-3.5 w-3.5" />}
                    >
                      Tem exercícios
                    </Badge>
                  ) : null}
                  {page.has_images ? <Badge tone="neutral">Tem imagens</Badge> : null}
                </div>
              </div>
              {poor ? (
                <p className="mt-2 flex items-start gap-1.5 rounded-card bg-red-50 px-2 py-1.5 text-xs text-red-950">
                  <AlertTriangle aria-hidden="true" className="mt-0.5 h-3.5 w-3.5" />
                  Texto pobre nesta página. O plano pode precisar de exemplo ou
                  leitura em voz alta.
                </p>
              ) : null}
            </li>
          );
        })}
      </ul>
    </div>
  );
}
