import { Check, FileText, X } from "lucide-react";
import type { ReactNode } from "react";

// Cada passo mostra um pedaço da tela em que ele acontece, com os dados da
// aula de exemplo. São desenhos estáticos: nada aqui é clicável.

function Fragment({ children }: { children: ReactNode }) {
  return (
    <div
      aria-hidden="true"
      className="flex h-56 min-w-0 flex-col justify-center rounded-card bg-paper p-5 text-sm"
    >
      {children}
    </div>
  );
}

function RoomFragment() {
  const has = ["Quadro branco", "Material impresso"];
  const lacks = ["Projetor", "Internet"];
  return (
    <Fragment>
      <div className="flex flex-wrap gap-1.5">
        {["50 min", "38 alunos", "Barulho alto"].map((item) => (
          <span key={item} className="rounded-badge bg-sheet px-2.5 py-1 font-medium shadow-sheet">
            {item}
          </span>
        ))}
      </div>
      <ul className="mt-4 space-y-2">
        {has.map((item) => (
          <li key={item} className="flex items-center gap-2.5">
            <span className="flex h-5 w-5 items-center justify-center rounded-[6px] bg-board text-white">
              <Check className="h-3.5 w-3.5" strokeWidth={3} />
            </span>
            {item}
          </li>
        ))}
        {lacks.map((item) => (
          <li key={item} className="flex items-center gap-2.5 text-ink-faint">
            <span className="h-5 w-5 rounded-[6px] border border-line-strong bg-sheet" />
            {item}
          </li>
        ))}
      </ul>
    </Fragment>
  );
}

function ExamFragment() {
  return (
    <Fragment>
      <div className="rounded-control bg-sheet p-3.5 shadow-sheet">
        <p className="flex items-center justify-between font-semibold">
          Prova, questão 3
          <span className="flex h-5 w-5 items-center justify-center rounded-full bg-mark text-white">
            <X className="h-3.5 w-3.5" strokeWidth={3} />
          </span>
        </p>
        <p className="mt-1.5 text-ink-soft">
          Em branco. O aluno anotou ao lado: “não entendi o que pede”.
        </p>
      </div>
      <div className="ml-5 h-4 w-px bg-line-strong" />
      <p className="rounded-control border border-hi-line bg-hi-tint px-3.5 py-2.5 text-hi-deep">
        <span className="font-semibold">Lacuna do Aluno C:</span> interpretar problema de várias
        etapas
      </p>
    </Fragment>
  );
}

function ReadFragment() {
  const readers = ["Turma toda", "Aluno A", "Aluno B", "Aluno C"];
  return (
    <Fragment>
      <p className="flex items-center gap-2.5 rounded-control bg-sheet px-3.5 py-2.5 font-medium shadow-sheet">
        <FileText className="h-4 w-4 shrink-0 text-ink-soft" />
        <span className="min-w-0 truncate">equacoes-do-primeiro-grau.pdf</span>
        <span className="ml-auto shrink-0 text-ink-soft">6 páginas</span>
      </p>
      <ul className="mt-3.5 grid grid-cols-2 gap-x-4 gap-y-2">
        {readers.map((reader) => (
          <li key={reader} className="flex items-center gap-2">
            <span className="flex h-5 w-5 items-center justify-center rounded-full bg-board text-white">
              <Check className="h-3 w-3" strokeWidth={3.5} />
            </span>
            {reader}
          </li>
        ))}
      </ul>
      <p className="mt-3.5 text-ink-soft">Todos leram as seis páginas.</p>
    </Fragment>
  );
}

const STEPS = [
  {
    title: "Descreva a sala",
    text: "Tempo de aula, lotação, barulho e o que existe de recurso. Você faz isso uma vez por turma, e o plano nunca pede o que a sala não tem.",
    fragment: <RoomFragment />,
  },
  {
    title: "Mostre onde cada aluno erra",
    text: "Envie uma prova corrigida ou escreva o que você observa. Cada lacuna aparece com a questão que a mostrou. É hipótese de trabalho, não diagnóstico.",
    fragment: <ExamFragment />,
  },
  {
    title: "Envie a aula",
    text: "Em PDF, até 25 páginas. Os alunos acompanhados e a turma leem cada página ao mesmo tempo, e você vê onde cada um se perde.",
    fragment: <ReadFragment />,
  },
];

/** Os três passos do professor, na ordem em que acontecem. */
export function Steps() {
  return (
    <ol className="mt-12 grid gap-6 md:grid-cols-3">
      {STEPS.map((step, index) => (
        <li key={step.title} className="min-w-0 rounded-frame bg-sheet p-3 shadow-sheet">
          {step.fragment}
          <div className="px-3 pb-4 pt-5">
            <h3 className="flex items-baseline gap-2.5 text-lg">
              <span aria-hidden="true" className="text-sm font-semibold tabular-nums text-ink-faint">
                {index + 1}
              </span>
              {step.title}
            </h3>
            <p className="mt-2 text-ink-soft">{step.text}</p>
          </div>
        </li>
      ))}
    </ol>
  );
}
