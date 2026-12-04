"use client";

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
  const quote = data.quotes.find((item) => item.evidence) ?? data.quotes[0];

  return (
    <div aria-live="polite" className="flex h-full flex-col">
      {/* A chave refaz a entrada a cada página: o conteúdo troca com um desfoque curto. */}
      <div key={data.page} className="swap-in flex flex-1 flex-col">
        <div className="flex items-baseline justify-between gap-4">
          <h3 className="text-xl">
            <span className="sr-only">Página {data.page}: </span>
            {data.title}
          </h3>
          <p className="shrink-0 text-sm tabular-nums text-ink-soft">
            {data.start} a {data.end} min
          </p>
        </div>
        <p className="mt-1.5 flex items-center gap-2 text-sm font-semibold text-mark-deep">
          <span aria-hidden="true" className="flex gap-[3px]">
            {data.stuck.map((who) => (
              <span key={who} className="block h-3.5 w-[3px] rotate-[16deg] rounded-full bg-mark" />
            ))}
          </span>
          {data.stuck.length === 1 ? "Trava" : "Travam"} {studentNames(data.stuck)}
        </p>

        <blockquote className="mt-4 text-base leading-relaxed">
          <mark>{data.excerpt}</mark>
        </blockquote>
        {quote ? (
          <figure className="mt-3.5 border-l-2 border-pen pl-3.5">
            <blockquote className="line-clamp-2 text-base text-pen">“{quote.text}”</blockquote>
            <figcaption className="mt-1 text-sm text-ink-soft">
              {quote.who}
              {quote.evidence ? `, visto na ${quote.evidence} da prova` : ""}
            </figcaption>
          </figure>
        ) : null}

        <div className="mt-auto pt-4">
          <div className="rounded-control bg-board-tint px-4 py-3.5">
            <p className="flex items-baseline justify-between gap-4 text-sm">
              <span className="font-semibold text-board">O que fazer</span>
              <span className="truncate text-ink-soft">
                com {joinList(data.action.uses) || "o que já está na sala"}
              </span>
            </p>
            <p className="mt-1.5 font-semibold">{data.action.title}</p>
            <p className="mt-1 line-clamp-2 text-sm text-ink-soft">{data.action.instruction}</p>
          </div>
        </div>
      </div>
    </div>
  );
}
