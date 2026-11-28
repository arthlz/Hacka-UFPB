"use client";

import { parseRejected } from "../../lib/plan";

/** Ideias que o plano descartou porque a sala não comporta, com o que entrou no lugar. */
export function RejectedIdeasBox({ ideas }: { ideas: string[] }) {
  if (!ideas.length) return null;
  return (
    <section aria-labelledby="descartadas-titulo" className="border-t-2 border-ink pt-3">
      <h3 id="descartadas-titulo" className="font-display text-xl font-bold">
        Ideias descartadas para esta sala
      </h3>
      <p className="muted mt-1 max-w-2xl">
        Seriam boas adaptações em outra escola. Aqui ficaram de fora porque pedem
        algo que a sala não tem, e cada uma foi trocada por uma alternativa que cabe.
      </p>
      <ul className="mt-4 grid gap-x-10 gap-y-4 md:grid-cols-2">
        {ideas.map((raw) => {
          const item = parseRejected(raw);
          return (
            <li key={raw} className="border-l-[3px] border-mark pl-4 text-base">
              <p className="font-bold">{item.idea}</p>
              {item.reason ? (
                <p className="text-ink-soft">
                  {item.where ? `${item.where}. ` : ""}Descartada porque {item.reason}.
                </p>
              ) : null}
              {item.instead ? (
                <p>
                  <span className="font-bold text-board">No lugar: </span>
                  {item.instead}
                </p>
              ) : null}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
