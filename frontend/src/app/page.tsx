import Link from "next/link";

import { SiteHeader } from "../components/SiteHeader";
import { GuestLink } from "../components/auth/GuestLink";
import { DemoProvider } from "../components/landing/DemoContext";
import { HeroStage } from "../components/landing/HeroStage";
import { TwoRooms } from "../components/landing/TwoRooms";
import { buttonClass } from "../components/ui/Button";

const EXAMPLE_HREF = "/planejar?classroom=cls_restrita&lesson=les_demo_mat";

// Os três passos são a própria sequência do professor: senta, entrega, escreve.
const STEPS = [
  {
    sprite: "professor-sentado",
    title: "Diga como é a sala",
    text: "Tempo de aula, número de alunos, barulho e o que existe de recurso: quadro, folhas impressas, projetor, internet. O plano nunca pede o que a sala não tem.",
  },
  {
    sprite: "professor-atividade",
    title: "Mostre onde cada aluno erra",
    text: "Envie uma prova corrigida ou escreva o que você observa. Das questões erradas sai um mapa de lacunas com a evidência ao lado. É hipótese de trabalho, não diagnóstico.",
  },
  {
    sprite: "professor-piloto",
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
        <DemoProvider>
          <section className="wrap pb-16 pt-8 lg:pb-24" data-enter>
            <div className="grid items-end gap-x-12 gap-y-6 lg:grid-cols-12">
              <h1 className="text-[2.5rem] leading-[1.02] tracking-[-0.035em] sm:text-4xl lg:col-span-7 xl:text-[4.25rem] xl:tracking-[-0.042em]">
                <span className="enter-line">
                  <span>Teste a aula antes</span>
                </span>
                <span className="enter-line">
                  <span>de dar a aula.</span>
                </span>
              </h1>
              <div className="enter-fade lg:col-span-5 lg:pb-1.5">
                <p className="max-w-[46ch] text-ink-soft">
                  Envie o PDF da aula e descreva a sala. Alunos simulados a partir
                  de provas corrigidas mostram, página por página, onde travam e
                  o que fazer com o que a sala tem.
                </p>
                <div className="mt-5 flex flex-wrap gap-3">
                  <GuestLink
                    href={EXAMPLE_HREF}
                    className={buttonClass({ size: "lg", className: "w-full sm:w-auto" })}
                  >
                    Testar a aula de exemplo
                  </GuestLink>
                  <Link
                    href="/entrar"
                    className={buttonClass({
                      size: "lg",
                      variant: "secondary",
                      className: "w-full sm:w-auto",
                    })}
                  >
                    Entrar
                  </Link>
                </div>
              </div>
            </div>

            <div className="enter-frame mt-8">
              <HeroStage />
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
            <ol className="mt-10 grid gap-10 md:grid-cols-3 md:gap-12">
              {STEPS.map((step, index) => (
                <li key={step.title} className="border-t-2 border-ink pt-4">
                  <div className="flex items-end justify-between gap-4">
                    <span
                      aria-hidden="true"
                      className="font-display text-3xl font-bold leading-none text-board"
                    >
                      {index + 1}
                    </span>
                    <img
                      src={`/sala/${step.sprite}.png`}
                      alt=""
                      className="h-24 w-auto"
                    />
                  </div>
                  <h3 className="mt-4 text-lg">{step.title}</h3>
                  <p className="mt-2 text-ink-soft">{step.text}</p>
                </li>
              ))}
            </ol>
          </section>

          <section
            id="duas-salas"
            aria-labelledby="duas-salas-titulo"
            className="on-board scroll-mt-8 bg-board py-16 text-white"
          >
            <div className="mx-auto max-w-6xl px-4 sm:px-6">
              <h2 id="duas-salas-titulo" className="max-w-3xl text-2xl text-white">
                A mesma página pede coisas diferentes em cada sala
              </h2>
              <p className="mt-4 max-w-2xl text-lg text-white/85">
                O que vai para o quadro numa escola sem projetor não é o que
                funciona numa sala com internet. Escolha outra página na régua
                acima: as duas salas mudam juntas.
              </p>

              <TwoRooms />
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
                  matrícula e escola são retirados do texto. Você vê o antes e o
                  depois, e só segue quando confirmar.
                </p>
                <p className="mt-4 max-w-measure text-ink-soft">
                  As sugestões são geradas por IA e descrevem barreiras da aula,
                  nunca um diagnóstico. A decisão final é de quem dá a aula.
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
                      <span
                        aria-hidden="true"
                        className="inline-block h-[1.1em] w-28 translate-y-[0.2em] rounded-sm bg-ink"
                      />
                      <span className="sr-only">(nome completo do aluno)</span>,
                      CPF{" "}
                      <span
                        aria-hidden="true"
                        className="inline-block h-[1.1em] w-32 translate-y-[0.2em] rounded-sm bg-ink"
                      />
                      <span className="sr-only">(número do CPF)</span>. Perde o foco
                      após 4 linhas de texto sem pausa.
                    </dd>
                  </div>
                  <div>
                    <dt className="text-sm text-ink-soft">A IA recebe</dt>
                    <dd className="mt-1">
                      Estudante: <mark>Aluno D</mark>, CPF <mark>removido</mark>.
                      Perde o foco após 4 linhas de texto sem pausa.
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
              <Link href="/entrar" className={buttonClass({ size: "lg" })}>
                Entrar
              </Link>
              <GuestLink
                href={EXAMPLE_HREF}
                className={buttonClass({ size: "lg", variant: "secondary" })}
              >
                Testar a aula de exemplo
              </GuestLink>
            </div>
            <p className="mt-4 text-sm text-ink-soft">
              Vai avaliar a demonstração?{" "}
              <GuestLink href="/planejar" className="font-bold text-mark-deep">
                Entrar sem cadastro
              </GuestLink>
              .
            </p>
          </section>
        </DemoProvider>
      </main>
      <footer className="border-t border-line">
        <p className="mx-auto max-w-6xl px-4 py-6 text-sm text-ink-soft sm:px-6">
          Isaila. Projeto do Hackathon UFPB, trilha de educação inclusiva.
        </p>
      </footer>
    </>
  );
}
