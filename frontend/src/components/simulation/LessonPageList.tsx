"use client";

import { AlertTriangle } from "lucide-react";

import { joinList } from "../../lib/labels";
import type { LessonPage } from "../../types/domain";

/** As páginas que os alunos vão ler, com o que já se sabe de cada uma antes do teste. */
export function LessonPageList({ pages }: { pages: LessonPage[] }) {
  return (
    <ol className="divide-y divide-line border-y border-line">
      {pages.map((page) => {
        const poor = page.text_quality === "POOR" || page.word_count < 10;
        const traits = [
          ...(page.has_dense_text ? ["texto denso"] : []),
          ...(page.has_exercises ? ["tem exercícios"] : []),
          ...(page.has_images ? ["tem imagens"] : []),
        ];
        return (
          <li key={page.page_index} className="flex gap-4 py-3">
            <span
              aria-hidden="true"
              className="w-8 shrink-0 font-display text-xl font-bold leading-tight"
            >
              {page.page_index}
            </span>
            <div className="min-w-0">
              <p className="font-bold">
                <span className="sr-only">Página {page.page_index}: </span>
                {page.title_guess || "Página sem título"}
              </p>
              <p className="text-sm text-ink-soft">
                {page.word_count} palavras
                {traits.length ? `, ${joinList(traits)}` : ""}
              </p>
              {poor ? (
                <p className="mt-1 flex items-start gap-1.5 text-sm font-bold text-mark-deep">
                  <AlertTriangle aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0" />
                  Quase não há texto legível nesta página. Se ela for uma imagem, o
                  teste não consegue ler o conteúdo.
                </p>
              ) : null}
            </div>
          </li>
        );
      })}
    </ol>
  );
}
