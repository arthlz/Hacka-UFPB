import type { Metadata } from "next";
import Link from "next/link";
import type { ReactNode } from "react";

import { SiteFooter } from "../../components/SiteFooter";
import { SiteHeader } from "../../components/SiteHeader";
import { buttonClass } from "../../components/ui/Button";

export const metadata: Metadata = { title: "Como usar" };

function B({ children }: { children: ReactNode }) {
  return <strong className="font-semibold text-ink">{children}</strong>;
}

const STEPS: Array<{ id: string; title: string; body: ReactNode }> = [
  {
    id: "turma",
    title: "Crie a turma",
    body: (
      <p>
        Só na primeira vez. Informe nome ou código, série, disciplina, duração da
        aula (15 a 180 min) e quantos alunos há (1 a 60). Cada turma guarda a
        própria sala e os próprios alunos. As turmas de exemplo já vêm prontas.
      </p>
    ),
  },
  {
    id: "sala",
    title: "Descreva a sala",
    body: (
      <>
        <p>
          Confira duração, lotação e barulho, e marque o que a sala tem: quadro
          branco, material impresso, projetor, internet, tablets, caixa de som e
          professor de apoio. A lista <B>O que esta sala não permite</B> mostra
          as regras que o plano vai respeitar.
        </p>
        <p>
          Ao terminar, clique em <B>Salvar ajustes da sala</B>.
        </p>
      </>
    ),
  },
  {
    id: "alunos",
    title: "Cadastre os alunos acompanhados",
    body: (
      <>
        <p>
          Clique em <B>Adicionar aluno</B> e siga os quatro passos: o perfil e o
          que você observa em sala; uma prova corrigida em PDF, PNG ou JPG de até
          15 MB, se tiver; a conferência do que foi retirado do texto; e salvar.
        </p>
        <p>
          Para ver como funciona sem dados reais, use <B>Usar exemplo fictício</B>{" "}
          e <B>Usar prova de exemplo</B>.
        </p>
      </>
    ),
  },
  {
    id: "material",
    title: "Envie o material da aula",
    body: (
      <p>
        Arraste o PDF ou clique em <B>Escolher PDF</B>. Servem slides ou apostila
        com texto selecionável, até 15 MB e 25 páginas. Se preferir, clique em{" "}
        <B>Usar a aula de exemplo</B>: Matemática do 8º ano, equações do primeiro
        grau.
      </p>
    ),
  },
  {
    id: "teste",
    title: "Teste a aula",
    body: (
      <p>
        Clique em <B>Testar aula</B>. O andamento passa por quatro etapas: nomes e
        documentos retirados, alunos e turma lendo a aula, plano conferido com a
        sala e plano pronto. O botão <B>Cancelar teste</B> interrompe a qualquer
        momento.
      </p>
    ),
  },
  {
    id: "resultado",
    title: "Leia o resultado",
    body: (
      <dl className="divide-y divide-line border-y border-line">
        {[
          [
            "Plano de aula",
            "O cronograma e a nota de BNCC, com os botões Copiar roteiro e Baixar roteiro.",
          ],
          [
            "Parecer da turma",
            "O ritmo previsto, onde cada aluno acompanhado trava e, em cada página, para quem é a ação, o que ela usa, como saber se deu certo e o que fazer se não der.",
          ],
          [
            "Materiais",
            "As folhas de atividade. Compare a folha-base com a versão de cada aluno, aprove e imprima.",
          ],
          [
            "Pós-aula",
            "Conte como foi a aula, por texto ou por voz, e decida quais sugestões vão para o PEI.",
          ],
        ].map(([name, text]) => (
          <div key={name} className="grid gap-x-6 gap-y-1 py-4 sm:grid-cols-[11rem_1fr]">
            <dt className="font-semibold text-ink">{name}</dt>
            <dd>{text}</dd>
          </div>
        ))}
      </dl>
    ),
  },
  {
    id: "mudou",
    title: "Se a sala mudar",
    body: (
      <p>
        Depois de um teste, <B>Ajustar o plano à nova sala</B> aproveita o que os
        alunos já disseram e troca só o que depende da sala.{" "}
        <B>Testar do zero na nova sala</B> faz todos lerem a aula de novo.
      </p>
    ),
  },
];

const NOTES: Array<{ id: string; title: string; items: string[] }> = [
  {
    id: "privacidade",
    title: "Privacidade",
    items: [
      "Nomes e documentos saem do texto antes de qualquer IA ler.",
      "O nome do aluno fica só no seu navegador. O sistema trabalha com um pseudônimo, como Aluno A.",
      "Quando o sistema pede que você confira o texto, sua confirmação fica registrada.",
    ],
  },
  {
    id: "limites",
    title: "Limites desta versão",
    items: [
      "O PDF precisa ter texto selecionável. Página escaneada ou manuscrita não é lida.",
      "A demonstração usa dados fictícios e respostas de exemplo, sem IA externa.",
      "O teste sugere. Quem decide é o professor.",
    ],
  },
];

export default function AjudaPage() {
  return (
    <>
      <SiteHeader variant="form" />
      <main id="conteudo" tabIndex={-1} className="wrap py-12 outline-none lg:py-20">
        <div className="grid gap-x-16 gap-y-10 lg:grid-cols-[14rem_minmax(0,44rem)]">
          <nav
            aria-label="Nesta página"
            className="hidden self-start text-sm lg:sticky lg:top-24 lg:block"
          >
            <ol className="space-y-1 border-l border-line">
              {STEPS.map((step, index) => (
                <li key={step.id}>
                  <a
                    href={`#${step.id}`}
                    className="nav-link -ml-px flex gap-2.5 border-l border-transparent py-1.5 pl-4 text-ink-soft no-underline hover:border-ink hover:text-ink"
                  >
                    <span className="tabular-nums text-ink-faint">{index + 1}</span>
                    {step.title}
                  </a>
                </li>
              ))}
              {NOTES.map((note) => (
                <li key={note.id}>
                  <a
                    href={`#${note.id}`}
                    className="nav-link -ml-px block border-l border-transparent py-1.5 pl-4 text-ink-soft no-underline hover:border-ink hover:text-ink"
                  >
                    {note.title}
                  </a>
                </li>
              ))}
            </ol>
          </nav>

          <div>
            <h1 className="text-3xl lg:text-4xl">Como usar o Isaila</h1>
            <p className="mt-5 max-w-measure text-lg text-ink-soft">
              Sete passos, do cadastro da turma ao plano na mão. Tudo acontece em{" "}
              <Link href="/planejar">Planejar aula</Link>.
            </p>
            <p className="mt-4 max-w-measure text-ink-soft">
              O botão <B>Testar aula</B> libera quando a turma tem a sala salva, ao
              menos um aluno acompanhado e o material da aula. Enquanto faltar
              algo, o texto ao lado do botão diz o quê.
            </p>

            <ol className="mt-14 space-y-12">
              {STEPS.map((step, index) => (
                <li key={step.id} id={step.id} className="scroll-mt-24">
                  <h2 className="flex items-baseline gap-3 text-xl">
                    <span aria-hidden="true" className="text-base tabular-nums text-ink-faint">
                      {index + 1}
                    </span>
                    {step.title}
                  </h2>
                  <div className="mt-3 space-y-3 text-ink-soft">{step.body}</div>
                </li>
              ))}
            </ol>

            {NOTES.map((note) => (
              <section key={note.id} id={note.id} className="mt-14 scroll-mt-24">
                <h2 className="text-xl">{note.title}</h2>
                <ul className="mt-3 space-y-2 text-ink-soft">
                  {note.items.map((item) => (
                    <li key={item} className="flex gap-3">
                      <span aria-hidden="true" className="mt-[0.7em] h-px w-3 shrink-0 bg-line-strong" />
                      {item}
                    </li>
                  ))}
                </ul>
              </section>
            ))}

            <div className="mt-16">
              <Link href="/planejar" className={buttonClass({ size: "lg" })}>
                Abrir o planejamento
              </Link>
            </div>
          </div>
        </div>
      </main>
      <SiteFooter />
    </>
  );
}
