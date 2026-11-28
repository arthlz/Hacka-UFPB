import { AlertTriangle, CheckCircle2, CircleDot } from "lucide-react";

import { cn } from "../../lib/cn";

export interface PageQuote {
  who: string;
  text: string;
  /** Ex.: "compreensão de texto" */
  barrier?: string;
  /** Ex.: "Q3" */
  evidence?: string | null;
}

export interface PageAction {
  id: string;
  title: string;
  priority?: string;
  instruction: string;
  targets: string;
  uses: string;
  /** false quando a ação pede algo que a sala não tem. */
  allowed?: boolean;
  success: string;
  fallback?: string;
  prepMinutes?: number;
}

const RISK = {
  HIGH: { label: "Risco alto", Icon: AlertTriangle, className: "text-mark-deep" },
  MEDIUM: { label: "Risco médio", Icon: CircleDot, className: "text-hi-deep" },
  LOW: { label: "Risco baixo", Icon: CheckCircle2, className: "text-ink-soft" },
} as const;

/**
 * Uma página da aula anotada: à esquerda o trecho do material e o que os alunos
 * disseram ao ler; à direita o que fazer na sala.
 */
export function AnnotatedPage({
  id,
  page,
  title,
  time,
  risk,
  stuck,
  excerpt,
  quotes,
  classNotes = [],
  lead,
  actions,
  assumptions = [],
  headingLevel = "h3",
}: {
  id?: string;
  page: number;
  title?: string;
  time?: string;
  risk?: "HIGH" | "MEDIUM" | "LOW";
  stuck: string;
  excerpt: string;
  quotes: PageQuote[];
  /** Observações sobre a turma inteira nesta página. */
  classNotes?: string[];
  lead?: string;
  actions: PageAction[];
  assumptions?: string[];
  headingLevel?: "h2" | "h3";
}) {
  const Heading = headingLevel;
  const riskMeta = risk ? RISK[risk] : null;

  return (
    <article id={id} aria-label={`Página ${page}`} className="scroll-mt-28">
      <header className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1 border-t-2 border-ink pt-3">
        <Heading className="font-display text-xl font-bold">
          Página {page}
          {title ? <span className="font-normal">, {title}</span> : null}
        </Heading>
        {time ? <p className="text-sm font-bold tabular-nums text-ink">{time}</p> : null}
      </header>
      <p className="mt-1 flex flex-wrap items-center gap-x-2 gap-y-1 text-sm text-ink-soft">
        {riskMeta ? (
          <span className={cn("inline-flex items-center gap-1 font-bold", riskMeta.className)}>
            <riskMeta.Icon aria-hidden="true" className="h-4 w-4" />
            {riskMeta.label}.
          </span>
        ) : null}
        <span>{stuck}</span>
      </p>

      <div className="mt-4 grid gap-5 lg:grid-cols-2 lg:gap-8">
        <section aria-label="No material">
          <h4 className="text-sm">No material</h4>
          <blockquote className="mt-2 rounded-card border border-line bg-sheet p-4 text-base leading-relaxed">
            <mark>{excerpt || "Página sem texto selecionável."}</mark>
          </blockquote>
          {quotes.length ? (
            <ul className="mt-4 space-y-3" aria-label="O que os alunos disseram ao ler">
              {quotes.map((quote) => (
                <li key={`${quote.who}-${quote.text}`}>
                  <figure className="border-l-[3px] border-pen pl-3">
                    <blockquote className="text-base text-pen">“{quote.text}”</blockquote>
                    <figcaption className="mt-0.5 text-sm text-ink-soft">
                      {quote.who}
                      {quote.barrier ? `, ${quote.barrier}` : ""}
                      {quote.evidence ? `. Visto na ${quote.evidence} da prova.` : "."}
                    </figcaption>
                  </figure>
                </li>
              ))}
            </ul>
          ) : (
            <p className="muted mt-3">Nenhum aluno relatou dificuldade nesta página.</p>
          )}
          {classNotes.map((note) => (
            <p key={note} className="mt-3 text-sm">
              <strong>Turma toda: </strong>
              {note}
            </p>
          ))}
        </section>

        <section
          aria-label="O que fazer"
          className="self-start rounded-card border border-board-line bg-board-tint/70 p-4"
        >
          <h4 className="text-sm text-board">O que fazer</h4>
          {lead ? <p className="mt-2 text-base font-bold text-ink">{lead}</p> : null}
          {actions.length ? (
            <ul className="mt-3 divide-y divide-board-line">
              {actions.map((action) => (
                <li key={action.id} className="py-3 first:pt-0 last:pb-0">
                  <p className="flex flex-wrap items-baseline gap-x-2 text-base">
                    <strong>{action.title}</strong>
                    {action.priority ? (
                      <span className="text-sm text-ink-soft">{action.priority}</span>
                    ) : null}
                  </p>
                  <p className="mt-1 text-base">{action.instruction}</p>
                  <dl className="mt-2 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
                    <dt className="font-bold text-board">Para</dt>
                    <dd>{action.targets}</dd>
                    <dt className="font-bold text-board">Usa</dt>
                    <dd>
                      {action.uses}
                      {action.allowed === false ? (
                        <strong className="ml-1 text-mark-deep">
                          Atenção: a sala não tem esse recurso.
                        </strong>
                      ) : null}
                      {action.prepMinutes ? `, com ${action.prepMinutes} min de preparo antes da aula` : ""}
                    </dd>
                    <dt className="font-bold text-board">Deu certo se</dt>
                    <dd>{action.success}</dd>
                    {action.fallback ? (
                      <>
                        <dt className="font-bold text-board">Se não der</dt>
                        <dd>{action.fallback}</dd>
                      </>
                    ) : null}
                  </dl>
                </li>
              ))}
            </ul>
          ) : (
            <p className="muted mt-2">Nenhuma adaptação necessária nesta página.</p>
          )}
          {assumptions.length ? (
            <ul className="mt-3 space-y-1 border-t border-board-line pt-3 text-sm text-ink-soft">
              {assumptions.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          ) : null}
        </section>
      </div>
    </article>
  );
}
