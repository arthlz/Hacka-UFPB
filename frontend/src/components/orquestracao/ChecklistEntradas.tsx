"use client";

import { Check, Circle, Info } from "lucide-react";

import type { TurmaOrquestrada } from "../../lib/orquestracaoApi";

interface ItemProps {
  pronto: boolean;
  titulo: string;
  detalhe: string;
  opcional?: boolean;
}

function Item({ pronto, titulo, detalhe, opcional }: ItemProps) {
  const Icone = pronto ? Check : Circle;
  return (
    <li className="flex gap-2.5">
      <Icone
        aria-hidden="true"
        className={cnIcone(pronto, opcional)}
      />
      <div className="min-w-0">
        <p className="text-sm font-semibold text-ink">
          {titulo}
          {opcional ? <span className="font-normal text-ink-faint"> (opcional)</span> : null}
          {!opcional && !pronto ? <span className="font-normal text-hi-deep"> (falta)</span> : null}
        </p>
        <p className="text-sm text-ink-soft">{detalhe}</p>
      </div>
    </li>
  );
}

function cnIcone(pronto: boolean, opcional?: boolean): string {
  const base = "mt-0.5 h-4 w-4 shrink-0";
  if (pronto) return `${base} text-board`;
  return `${base} ${opcional ? "text-pen" : "text-line-strong"}`;
}

export function ChecklistEntradas({
  turma,
  aulaIniciada,
}: {
  turma: TurmaOrquestrada | null;
  aulaIniciada: boolean;
}) {
  const temTurma = Boolean(turma);
  const temAlunos = Boolean(turma && turma.alunos.length > 0);
  const salaConfirmada = Boolean(turma && turma.sala.total_cadeiras > 0);

  return (
    <section className="rounded-card border border-line bg-sheet p-5 shadow-sheet sm:p-6 print:hidden">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-lg font-semibold">O que você informa</h2>
        <span className="inline-flex items-center gap-1.5 text-sm text-ink-soft">
          <Info aria-hidden="true" className="h-4 w-4" />
          Os agentes não inventam nada disto. Eles decidem o plano e os assentos.
        </span>
      </div>

      <div className="mt-5 grid gap-x-10 gap-y-6 sm:grid-cols-2">
        <div>
          <p className="mb-3 text-sm font-semibold text-ink-soft">Antes de começar</p>
          <ul className="space-y-3">
            <Item
              pronto={temTurma}
              titulo="Turma, série, duração e recursos"
              detalhe="Quantos alunos, quanto tempo de aula e o que existe na sala (quadro, cópias, projetor)."
            />
            <Item
              pronto={temTurma}
              titulo="Descrição e dinâmica da turma"
              detalhe="Como a turma se comporta, onde dispersa e que barulho e circulação existem."
            />
            <Item
              pronto={temAlunos}
              titulo="Cada aluno acompanhado"
              detalhe="Descrição livre do que trava e do que ajuda, mais a posição atual na sala."
            />
            <Item
              pronto={salaConfirmada}
              titulo="Fotos da sala e número de cadeiras"
              detalhe="Você confere o que a IA leu nas fotos: cadeiras, fileiras, quadro, porta e janelas."
            />
            <Item
              pronto={aulaIniciada}
              titulo="Disciplina, assunto e habilidade da BNCC"
              detalhe="Você digita o assunto e o sistema sugere a habilidade. Basta confirmar."
            />
          </ul>
        </div>

        <div>
          <p className="mb-3 text-sm font-semibold text-ink-soft">Pode entrar depois</p>
          <ul className="space-y-3">
            <Item
              opcional
              pronto={false}
              titulo="Capítulo ou texto base do livro"
              detalhe="Entra na aula e no roteiro de slides. Sem ele, o plano sai só com o assunto."
            />
            <Item
              opcional
              pronto={false}
              titulo="Correção manual da sala"
              detalhe="Se a foto não servir ou a contagem divergir, o professor ajusta cadeiras e grade à mão."
            />
            <Item
              opcional
              pronto={false}
              titulo="Mais de uma foto da mesma sala"
              detalhe="Ângulos diferentes ajudam a contar cadeiras e a localizar porta, janela e quadro."
            />
          </ul>
        </div>
      </div>
    </section>
  );
}
