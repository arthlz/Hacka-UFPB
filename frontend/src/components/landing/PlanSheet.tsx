import { studentNames } from "../../lib/labels";
import { SAMPLE_LESSON, SAMPLE_PAGES } from "../../lib/sample";

function forWhom(targets: string[]): string {
  return targets.length === 1 && targets[0] === "Turma toda"
    ? "a turma toda"
    : studentNames(targets);
}

/**
 * O roteiro da aula de exemplo como a folha que o professor imprime. As linhas
 * vêm do mesmo resultado que a janela do topo mostra.
 */
export function PlanSheet() {
  return (
    <div className="relative mx-auto w-full max-w-[34rem]">
      {/* A folha de trás: o plano tem mais de uma página. */}
      <div
        aria-hidden="true"
        className="absolute inset-x-3 -bottom-2 top-2 rounded-[6px] bg-sheet shadow-sheet"
      />
      <article
        aria-label="Roteiro impresso da aula de exemplo"
        className="relative rounded-[6px] bg-sheet px-7 py-8 shadow-frame sm:px-9"
      >
        <p className="text-sm text-ink-soft">Roteiro da aula, 8º ano B</p>
        <h3 className="mt-1 text-xl">{SAMPLE_LESSON.title}</h3>
        <p className="mt-1 text-sm text-ink-soft">
          {SAMPLE_LESSON.minutes} min, quadro branco e material impresso
        </p>

        <ol className="mt-6 border-t border-ink">
          {SAMPLE_PAGES.map((page) => (
            <li
              key={page.page}
              className="grid grid-cols-[3.75rem_1fr] gap-x-4 border-b border-line py-3 text-sm"
            >
              <span className="font-semibold tabular-nums">
                {page.start} a {page.end}
              </span>
              <span>
                <span className="font-semibold">{page.action.title}</span>
                <span className="block text-ink-soft">
                  Para {forWhom(page.action.targets)}. Deu certo se{" "}
                  {page.action.success.charAt(0).toLowerCase() + page.action.success.slice(1)}
                </span>
              </span>
            </li>
          ))}
        </ol>
        <p className="mt-4 text-xs text-ink-faint">
          Sugestões pedagógicas geradas por IA. A decisão final é do professor.
        </p>
      </article>
    </div>
  );
}
