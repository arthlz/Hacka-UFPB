import Link from "next/link";

import { SiteHeader } from "../components/SiteHeader";
import { HeroDemo } from "../components/landing/HeroDemo";
import { buttonClass } from "../components/ui/Button";
import { SAMPLE_PAGES, SAMPLE_REJECTED } from "../lib/sample";

const EXAMPLE_HREF = "/planejar?classroom=cls_restrita&lesson=les_demo_mat";

const STEPS = [
  {
    title: "Diga como é a sala",
    text: "Tempo de aula, número de alunos, barulho e o que existe de recurso: quadro, folhas impressas, projetor, internet. O plano nunca pede o que a sala não tem.",
  },
  {
    title: "Mostre onde cada aluno erra",
    text: "Envie uma prova corrigida ou escreva o que você observa. Das questões erradas sai um mapa de lacunas com a evidência ao lado. É hipótese de trabalho, não diagnóstico.",
  },
  {
    title: "Envie a aula e teste",
    text: "Em PDF, até 25 páginas. Os alunos simulados e a turma leem cada página ao mesmo tempo, e em poucos segundos você vê onde cada um se perde.",
  },
];

const AUDIENCES = [
  {
    who: "Quem dá a aula",
    text: "Sai com o que fazer em cada página, quanto tempo reservar e como saber se deu certo. Tudo cabe em uma folha impressa.",
  },
  {
    who: "AEE e professores de apoio",
    text: "Recebem, por aluno, a lacuna vista na prova, onde ele travou nesta aula e a adaptação combinada, prontos para entrar no PEI.",
  },
  {
    who: "Coordenação e gestão",
    text: "Têm um registro do que foi adaptado, para quem e com qual recurso, sem depender de equipamento novo na escola.",
  },
];

export default function Landing() {
  return (
    <>
      <SiteHeader variant="site" />
      <main id="conteudo" tabIndex={-1} className="outline-none">
        <section className="mx-auto max-w-6xl px-4 pb-14 pt-12 sm:px-6 sm:pt-20">
          <h1 className="max-w-4xl text-3xl sm:text-4xl">
            Descubra onde a aula trava antes de entrar na sala.
          </h1>
          <p className="mt-6 max-w-2xl text-lg text-ink-soft">
            Você envia o material e descreve a sala. Alunos simulados a partir de
            provas corrigidas leem a aula página por página e mostram onde se
            perdem. Você recebe o que fazer em cada momento, só com o que a sua
            sala tem.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link href="/orquestrar" className={buttonClass({ size: "lg" })}>
              Orquestrar turma e aula (DeepSeek ao vivo)
            </Link>
            <Link
              href={EXAMPLE_HREF}
              className={buttonClass({ size: "lg", variant: "secondary" })}
            >
              Testar a aula de exemplo
            </Link>
          </div>
          <div className="mt-12 sm:mt-16">
            <HeroDemo />
          </div>
        </section>

        <section
          id="como-funciona"
          aria-labelledby="como-funciona-titulo"
          className="mx-auto max-w-6xl scroll-mt-8 px-4 py-14 sm:px-6"
        >
          <h2 id="como-funciona-titulo" className="text-2xl">
            Três passos antes do sinal bater
          </h2>
          <ol className="mt-8 grid gap-8 md:grid-cols-3 md:gap-10">
            {STEPS.map((step, index) => (
              <li key={step.title} className="border-t-2 border-ink pt-4">
                <span
                  aria-hidden="true"
                  className="font-display text-3xl font-bold leading-none text-board"
                >
                  {index + 1}
                </span>
                <h3 className="mt-3 text-lg">{step.title}</h3>
                <p className="mt-2 text-ink-soft">{step.text}</p>
              </li>
            ))}
          </ol>
        </section>

        <section
          id="duas-salas"
          aria-labelledby="duas-salas-titulo"
          className="scroll-mt-8 bg-board py-14 text-white"
        >
          <div className="mx-auto max-w-6xl px-4 sm:px-6">
            <h2 id="duas-salas-titulo" className="max-w-3xl text-2xl text-white">
              A mesma aula pede planos diferentes em cada sala
            </h2>
            <p className="mt-4 max-w-2xl text-lg text-white/85">
              O que vai para o quadro numa escola sem projetor não é o que funciona
              numa sala com internet. O Simulador refaz o plano quando a sala muda.
            </p>
            <div className="mt-8 hidden md:block">
              <table className="w-full border-collapse text-left text-base">
                <caption className="sr-only">
                  Primeira adaptação sugerida em cada página da aula de exemplo, por sala
                </caption>
                <thead>
                  <tr className="border-b-2 border-white text-sm">
                    <th scope="col" className="py-2 pr-4 font-bold">
                      Página
                    </th>
                    <th scope="col" className="py-2 pr-4 font-bold">
                      Só quadro e material impresso, 38 alunos
                    </th>
                    <th scope="col" className="py-2 font-bold">
                      Com projetor e internet, 28 alunos
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {SAMPLE_PAGES.map((page) => (
                    <tr key={page.page} className="border-b border-white/30 align-top">
                      <th scope="row" className="py-3 pr-4 font-normal">
                        <span className="font-display text-lg font-bold">{page.page}</span>{" "}
                        <span className="text-white/85">{page.title}</span>
                      </th>
                      <td className="py-3 pr-4">{page.action.title}</td>
                      <td className="py-3">
                        {page.equipped.title === page.action.title ? (
                          <span className="text-white/85">Igual: {page.equipped.title.toLowerCase()}</span>
                        ) : (
                          page.equipped.title
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <ul className="mt-8 divide-y divide-white/30 border-y-2 border-white md:hidden">
              {SAMPLE_PAGES.map((page) => (
                <li key={page.page} className="py-3">
                  <p>
                    <span className="font-display text-lg font-bold">{page.page}</span>{" "}
                    <span className="text-white/85">{page.title}</span>
                  </p>
                  <dl className="mt-1 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
                    <dt className="text-white/85">Só quadro e impresso</dt>
                    <dd>{page.action.title}</dd>
                    <dt className="text-white/85">Com projetor e internet</dt>
                    <dd>{page.equipped.title}</dd>
                  </dl>
                </li>
              ))}
            </ul>

            <h3 className="mt-12 text-lg text-white">
              Ideias que ficaram de fora na sala sem recursos
            </h3>
            <ul className="mt-4 grid gap-x-10 gap-y-5 md:grid-cols-2">
              {SAMPLE_REJECTED.map((item) => (
                <li key={item.idea} className="border-l-[3px] border-hi pl-4">
                  <p className="font-bold">{item.idea}</p>
                  <p className="mt-1 text-white/85">
                    Descartada porque {item.reason}. No lugar:{" "}
                    <strong className="text-white">{item.instead.toLowerCase()}</strong>.
                  </p>
                </li>
              ))}
            </ul>
          </div>
        </section>

        <section
          aria-labelledby="para-quem-titulo"
          className="mx-auto max-w-6xl px-4 py-14 sm:px-6"
        >
          <h2 id="para-quem-titulo" className="text-2xl">
            Para quem trabalha com a turma
          </h2>
          <dl className="mt-8 grid gap-8 md:grid-cols-3 md:gap-10">
            {AUDIENCES.map((item) => (
              <div key={item.who}>
                <dt className="text-lg font-bold">{item.who}</dt>
                <dd className="mt-2 text-ink-soft">{item.text}</dd>
              </div>
            ))}
          </dl>
        </section>

        <section
          id="privacidade"
          aria-labelledby="privacidade-titulo"
          className="scroll-mt-8 border-y border-line bg-paper-dim py-14"
        >
          <div className="mx-auto grid max-w-6xl gap-10 px-4 sm:px-6 lg:grid-cols-2">
            <div>
              <h2 id="privacidade-titulo" className="text-2xl">
                O nome do aluno não chega à IA
              </h2>
              <p className="mt-4 max-w-measure text-ink-soft">
                Antes de qualquer IA ler uma prova ou uma observação, nome, CPF,
                matrícula e escola são retirados do texto. Você vê o antes e o depois,
                e só segue quando confirmar.
              </p>
              <p className="mt-4 max-w-measure text-ink-soft">
                As sugestões são geradas por IA e descrevem barreiras da aula, nunca
                um diagnóstico. A decisão final é de quem dá a aula.
              </p>
            </div>
            <figure className="self-start rounded-card border border-line bg-sheet p-5">
              <figcaption className="text-sm font-bold">
                O que acontece com uma observação sua
              </figcaption>
              <dl className="mt-3 space-y-3 text-base">
                <div>
                  <dt className="text-sm text-ink-soft">Você escreve</dt>
                  <dd className="mt-1">
                    Estudante:{" "}
                    <span aria-hidden="true" className="inline-block h-[1.1em] w-28 translate-y-[0.2em] rounded-sm bg-ink" />
                    <span className="sr-only">(nome completo do aluno)</span>, CPF{" "}
                    <span aria-hidden="true" className="inline-block h-[1.1em] w-32 translate-y-[0.2em] rounded-sm bg-ink" />
                    <span className="sr-only">(número do CPF)</span>. Perde o foco após 4 linhas de texto sem pausa.
                  </dd>
                </div>
                <div>
                  <dt className="text-sm text-ink-soft">A IA recebe</dt>
                  <dd className="mt-1">
                    Estudante: <mark>Aluno D</mark>, CPF <mark>removido</mark>. Perde o
                    foco após 4 linhas de texto sem pausa.
                  </dd>
                </div>
              </dl>
            </figure>
          </div>
        </section>

        <section className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
          <h2 className="max-w-3xl text-2xl">
            Comece pela próxima aula que você vai dar.
          </h2>
          <div className="mt-6 flex flex-wrap gap-3">
            <Link href="/cadastro" className={buttonClass({ size: "lg" })}>
              Criar cadastro
            </Link>
            <Link
              href={EXAMPLE_HREF}
              className={buttonClass({ size: "lg", variant: "secondary" })}
            >
              Testar a aula de exemplo
            </Link>
          </div>
        </section>
      </main>
      <footer className="border-t border-line">
        <p className="mx-auto max-w-6xl px-4 py-6 text-sm text-ink-soft sm:px-6">
          Simulador de Sala de Aula. Projeto do Hackathon UFPB, trilha de educação
          inclusiva.
        </p>
      </footer>
    </>
  );
}
