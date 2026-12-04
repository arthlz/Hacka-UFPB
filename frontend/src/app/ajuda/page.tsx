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
      <>
        <p>
          Sem nenhuma turma cadastrada, informe nome ou código, série, disciplina,
          duração da aula (15 a 180 min) e quantos alunos há (1 a 60). Depois,{" "}
          <B>Cadastrar nova turma</B> fica na barra lateral.
        </p>
        <p>
          Cada turma guarda a própria sala e os próprios alunos. As turmas de
          exemplo já vêm prontas e não aceitam aluno novo.
        </p>
      </>
    ),
  },
  {
    id: "sala",
    title: "Descreva a sala",
    body: (
      <>
        <p>
          Se quiser, comece por fotos da sala vazia: <B>Escolher fotos</B>,
          confirme que não há ninguém nelas e clique em <B>Ler as fotos</B>. A foto
          não sai do seu navegador, e a leitura só propõe o preenchimento.
        </p>
        <p>
          Revise o mobiliário e o layout (quadro, mesa, porta, janelas, fileiras e
          carteiras), os recursos (impresso, projetor, internet, caixa de som,
          tablets, tomadas e professor de apoio) e as condições do ambiente
          (iluminação, reflexos, barulho, lotação e duração). O mapa da sala
          acompanha cada campo.
        </p>
        <p>
          Clique em <B>Salvar sala</B>. Sem isso, a simulação não libera.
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
          Clique em <B>Cadastrar aluno</B> e preencha a ficha: nome, o que ele já
          faz bem, as barreiras e os apoios que funcionam. Em <em>Adicionais</em>{" "}
          entram observações, gatilhos sensoriais, perfil ou laudo e a prova
          corrigida em PDF, se houver. É preciso escrever ao menos uma barreira,
          um apoio ou uma observação.
        </p>
        <p>
          <B>Conferir antes de salvar</B> mostra, lado a lado, o que você escreveu e
          o que fica guardado. Marque que leu a coluna da direita e clique em{" "}
          <B>Salvar aluno</B>. O nome real não é enviado à IA nem gravado no banco.
        </p>
        <p>
          Cada aluno ganha uma carteira no mapa. Toque nela para editar, remover ou
          mudar de lugar. Para só ver como funciona, abra uma turma de exemplo.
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
      "Salvar aluno só libera depois da conferência do texto que fica guardado.",
      "Nada do seu cadastro é enviado a uma IA, e a senha fica guardada embaralhada.",
    ],
  },
  {
    id: "limites",
    title: "Limites desta versão",
    items: [
      "O PDF precisa ter texto selecionável. Página escaneada ou manuscrita não é lida.",
      "A demonstração usa dados fictícios e respostas de exemplo, sem IA externa.",
      "As turmas ainda não são separadas por conta, e não há recuperação de senha.",
      "O teste sugere. Quem decide é o professor.",
    ],
  },
];

const TOC = [
  { id: "entrar", label: "Como entrar", n: null },
  ...STEPS.map((step, index) => ({ id: step.id, label: step.title, n: index + 1 })),
  ...NOTES.map((note) => ({ id: note.id, label: note.title, n: null })),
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
              {TOC.map((item) => (
                <li key={item.id}>
                  <a
                    href={`#${item.id}`}
                    className="nav-link -ml-px flex gap-2.5 border-l border-transparent py-1.5 pl-4 text-ink-soft no-underline hover:border-ink hover:text-ink"
                  >
                    {item.n ? (
                      <span className="tabular-nums text-ink-faint">{item.n}</span>
                    ) : null}
                    {item.label}
                  </a>
                </li>
              ))}
            </ol>
          </nav>

          <div>
            <h1 className="text-3xl lg:text-4xl">Como usar o Isaila</h1>
            <p className="mt-5 max-w-measure text-lg text-ink-soft">
              Do cadastro da turma ao plano na mão. Tudo acontece em{" "}
              <Link href="/planejar">Planejar aula</Link>.
            </p>

            <div className="mt-8 rounded-card border border-board-line bg-board-tint px-5 py-4">
              <p className="font-semibold text-board">Em dois minutos</p>
              <p className="mt-1 text-ink">
                Abra a turma, salve a sala, confira os alunos, envie o PDF da aula,
                clique em <B>Testar aula</B> e leia o plano página a página.
              </p>
            </div>

            <section id="entrar" className="mt-14 scroll-mt-24">
              <h2 className="text-xl">Como entrar</h2>
              <div className="mt-3 space-y-3 text-ink-soft">
                <p>
                  Com conta, use <B>Entrar</B> na página inicial. Quem ainda não tem
                  conta segue por <B>Criar cadastro</B>. Para só conhecer,{" "}
                  <B>Entrar sem cadastro</B> abre o planejamento na demonstração.
                </p>
                <p>
                  A conta identifica você, mas as turmas ainda não são separadas por
                  conta: quem usa o mesmo servidor vê as mesmas turmas.
                </p>
                <p>
                  A etapa <B>Simular aula</B> fica bloqueada até a turma ter a sala
                  revisada e salva e ao menos um aluno acompanhado. Dentro dela, o
                  botão <B>Testar aula</B> espera o material da aula. Enquanto faltar
                  algo, a barra lateral e o texto ao lado do botão dizem o quê.
                </p>
              </div>
            </section>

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
