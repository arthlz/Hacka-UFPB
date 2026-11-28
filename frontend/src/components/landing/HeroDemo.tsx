"use client";

import { useState } from "react";

import { joinList } from "../../lib/labels";
import { SAMPLE_LESSON, SAMPLE_PAGES } from "../../lib/sample";
import { AnnotatedPage } from "../plan/AnnotatedPage";
import { TimeRuler } from "../plan/TimeRuler";

/** O resultado real da aula de exemplo, navegável pela régua. */
export function HeroDemo() {
  const [selected, setSelected] = useState(3);
  const page = SAMPLE_PAGES.find((item) => item.page === selected) ?? SAMPLE_PAGES[0];

  return (
    <div className="rounded-card border border-line bg-sheet p-4 sm:p-7">
      <p className="text-sm text-ink-soft">
        Aula de exemplo: <strong className="text-ink">{SAMPLE_LESSON.title}</strong>,{" "}
        {SAMPLE_LESSON.minutes} min, {SAMPLE_LESSON.room}.
      </p>
      <div className="mt-4">
        <TimeRuler
          label="Linha do tempo da aula de exemplo"
          slots={SAMPLE_PAGES.map((item) => ({
            page: item.page,
            start: item.start,
            end: item.end,
            stuck: item.stuck.length,
            title: item.title,
          }))}
          selected={selected}
          onSelect={setSelected}
          tone="plain"
        />
        <p className="mt-2 text-sm text-ink-soft">
          Cada faixa é uma página da aula, na largura do tempo que ela ocupa. Cada
          risco vermelho é um aluno que trava ali. Escolha uma página.
        </p>
      </div>
      <div className="mt-6" aria-live="polite">
        <AnnotatedPage
          page={page.page}
          title={page.title}
          time={`dos ${page.start} aos ${page.end} min`}
          stuck={`${page.stuck.length === 1 ? "Trava" : "Travam"}: ${joinList(page.stuck)}.`}
          excerpt={page.excerpt}
          quotes={page.quotes}
          actions={[
            {
              id: `amostra-${page.page}`,
              title: page.action.title,
              instruction: page.action.instruction,
              targets: joinList(page.action.targets),
              uses: joinList(page.action.uses) || "nenhum recurso extra",
              success: page.action.success,
            },
          ]}
        />
      </div>
    </div>
  );
}
