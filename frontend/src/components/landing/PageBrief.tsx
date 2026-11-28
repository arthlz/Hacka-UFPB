"use client";

import Link from "next/link";

import { joinList, studentNames } from "../../lib/labels";
import { SAMPLE_PAGES } from "../../lib/sample";
import { useDemoPage } from "./DemoContext";

/**
 * O que o professor recebe para a página escolhida na régua: o trecho, a fala
 * do aluno e a ação. É o resultado real do teste, resumido para a página inicial.
 */
export function PageBrief() {
  const { page } = useDemoPage();
  const data = SAMPLE_PAGES.find((item) => item.page === page) ?? SAMPLE_PAGES[0];
  const quote = data.quotes[0];

  return (
    <div className="mt-10 border-t-2 border-ink pt-4" aria-live="polite">
      <p className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1">
        <span className="font-display text-xl font-bold">
          Página {data.page}, {data.title}
        </span>
        <span className="text-sm font-bold tabular-nums">
          dos {data.start} aos {data.end} min
        </span>
      </p>
      <p className="mt-1 text-sm font-bold text-mark-deep">
        {data.stuck.length === 1 ? "Trava" : "Travam"}:{" "}
        {studentNames(data.stuck)}.
      </p>
      <blockquote className="mt-3 text-base leading-relaxed">
        <mark>{data.excerpt}</mark>
      </blockquote>
      {quote ? (
        <p className="mt-3 border-l-[3px] border-pen pl-3 text-sm">
          <span className="text-pen">“{quote.text}”</span>{" "}
          <span className="text-ink-soft">
            {quote.who}
            {quote.evidence ? `, visto na ${quote.evidence} da prova` : ""}.
          </span>
        </p>
      ) : null}
      <p className="mt-4">
        <strong>O que fazer: </strong>
        {data.action.title.toLowerCase()}. <span className="text-ink-soft">Usa{" "}
        {joinList(data.action.uses) || "nenhum recurso extra"}.</span>
      </p>
      <Link
        href="/planejar?classroom=cls_restrita&lesson=les_demo_mat"
        className="mt-4 inline-block text-sm font-bold text-board"
      >
        Abrir esta aula no planejamento
      </Link>
    </div>
  );
}
