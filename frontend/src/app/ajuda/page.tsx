import type { Metadata } from "next";
import Link from "next/link";

import { SiteHeader } from "../../components/SiteHeader";
import { buttonClass } from "../../components/ui/Button";

export const metadata: Metadata = { title: "Como usar" };

function Step({ n, title, children }: { n: number; title: string; children: React.ReactNode }) {
  return (
    <section aria-labelledby={`passo-${n}`} className="mt-10">
      <h2 id={`passo-${n}`} className="flex items-baseline gap-3 text-xl">
        <span aria-hidden="true" className="font-display text-2xl font-bold text-board">
          {n}.
        </span>
        {title}
      </h2>
      <div className="mt-3 space-y-3 text-ink-soft">{children}</div>
    </section>
  );
}

export default function AjudaPage() {
  return (
    <>
      <SiteHeader variant="form" />
      <main id="conteudo" tabIndex={-1} className="mx-auto max-w-3xl px-4 py-10 outline-none sm:px-6 sm:py-14">
        <h1 className="text-3xl sm:text-4xl">Como submeter uma aula</h1>
        <p className="mt-3 max-w-measure text-ink-soft">
          Teste a aula antes de entrar em sala: descreva a sala, cadastre os alunos
          acompanhados, envie o material e rode o teste. Tudo acontece em{" "}
          <Link href="/planejar" className="font-bold text-pen underline underline-offset-4">
            Planejar aula
          </Link>
          .
        </p>

        <div className="mt-6 rounded-card border border-board-line bg-board-tint p-4">
          <p className="font-bold text-board">Resumo em 2 minutos</p>
          <p className="mt-1 text-ink-soft">
            Escolha a sala → confira os alunos → envie o PDF da aula →{" "}
            <strong className="text-ink">Testar aula</strong> → leia o plano página a página.
          </p>
        </div>

        <section aria-labelledby="requisitos" className="mt-10">
          <h2 id="requisitos" className="text-xl">
            O que é preciso
          </h2>
          <p className="mt-3 text-ink-soft">
            O botão <strong className="text-ink">Testar aula</strong> só libera quando a turma tem:
          </p>
          <ul className="mt-2 list-disc space-y-1 pl-6 text-ink-soft">
            <li>a <strong className="text-ink">sala</strong> descrita e salva;</li>
            <li>ao menos <strong className="text-ink">um aluno</strong> acompanhado;</li>
            <li>o <strong className="text-ink">material</strong> da aula (PDF ou a aula de exemplo).</li>
          </ul>
          <p className="mt-2 text-ink-soft">
            Se faltar algo, o botão fica desabilitado e o texto ao lado diz o que falta.
          </p>
        </section>

        <Step n={1} title="Criar a turma (só na primeira vez)">
          <p>
            Sem nenhuma turma cadastrada, informe nome ou código, série ou ano, disciplina,
            duração (15 a 180 min) e a quantidade de alunos (1 a 60). A turma guarda a própria
            sala e os próprios alunos. As turmas de exemplo já vêm liberadas.
          </p>
        </Step>

        <Step n={2} title="Contexto da sala">
          <p>
            Revise duração e lotação, o barulho (baixo, moderado ou alto) e o que a sala tem:
            quadro branco, material impresso, projetor, internet, tablets individuais, caixa de som
            e assistente ou professor de apoio. Ao lado, <em>O que esta sala não permite</em> mostra
            as regras que o plano é obrigado a respeitar.
          </p>
          <p>Depois de alterar, clique em <strong className="text-ink">Salvar ajustes da sala</strong>.</p>
        </Step>

        <Step n={3} title="Alunos acompanhados">
          <p>
            Clique em <strong className="text-ink">Adicionar aluno</strong>. O assistente tem quatro
            passos: <strong className="text-ink">Perfil</strong> (escolha o perfil, escreva o que observa
            em sala e os gatilhos sensoriais), <strong className="text-ink">Prova</strong> (PDF, PNG ou JPG
            até 15 MB; opcional), <strong className="text-ink">Privacidade</strong> (confira o que foi
            retirado e marque a caixa se o sistema pedir) e <strong className="text-ink">Salvar</strong>.
          </p>
          <p>
            Para só ver como funciona, use <strong className="text-ink">Usar exemplo fictício</strong> e{" "}
            <strong className="text-ink">Usar prova de exemplo (dados fictícios)</strong>. O nome real
            nunca é enviado à IA nem gravado no banco.
          </p>
        </Step>

        <Step n={4} title="Material da aula">
          <p>
            Arraste o PDF ou clique em <strong className="text-ink">Escolher PDF</strong>: slides ou
            apostila com texto selecionável, até 15 MB e 25 páginas. Ou use{" "}
            <strong className="text-ink">Usar a aula de exemplo</strong> (Matemática do 8º ano:
            equações do primeiro grau).
          </p>
        </Step>

        <Step n={5} title="Testar aula">
          <p>
            Clique em <strong className="text-ink">Testar aula</strong>. O progresso mostra quatro etapas:
            nomes e documentos retirados; alunos e turma leem a aula; plano conferido com a sala;
            plano pronto. Dá para <strong className="text-ink">Cancelar teste</strong> a qualquer momento.
          </p>
        </Step>

        <Step n={6} title="Ler o resultado">
          <p>O resultado aparece em quatro blocos:</p>
          <ul className="list-disc space-y-1 pl-6">
            <li>
              <strong className="text-ink">Plano de aula</strong> — cronograma e nota de BNCC, com
              <em> Copiar roteiro</em> e <em>Baixar roteiro</em>.
            </li>
            <li>
              <strong className="text-ink">Parecer da turma</strong> — o ritmo previsto, onde cada aluno
              acompanhado encontra atrito e cada página anotada com <em>Para, Usa, Deu certo se</em> e{" "}
              <em>Se não der</em>.
            </li>
            <li>
              <strong className="text-ink">Materiais</strong> — as atividades e suas folhas: compare a
              folha-base com a versão personalizada, aprove e imprima a cópia do aluno.
            </li>
            <li>
              <strong className="text-ink">Pós-aula</strong> — conte como foi a aula, por texto ou fala,
              e decida as sugestões para o PEI.
            </li>
          </ul>
        </Step>

        <Step n={7} title="Mudou a sala?">
          <p>
            Depois de um teste, você pode <strong className="text-ink">Ajustar o plano à nova sala</strong>{" "}
            (reaproveita o parecer dos alunos) ou <strong className="text-ink">Testar do zero na nova sala</strong>.
          </p>
        </Step>

        <section aria-labelledby="privacidade" className="mt-10">
          <h2 id="privacidade" className="text-xl">
            Privacidade
          </h2>
          <ul className="mt-3 list-disc space-y-1 pl-6 text-ink-soft">
            <li>Nomes e documentos são retirados antes de qualquer IA ler o texto.</li>
            <li>O nome do aluno fica só no seu navegador; o sistema usa um pseudônimo (Aluno A, Aluno B…).</li>
            <li>A conferência de privacidade fica registrada quando o sistema pede revisão.</li>
          </ul>
        </section>

        <section aria-labelledby="limites" className="mt-10">
          <h2 id="limites" className="text-xl">
            Limites desta versão
          </h2>
          <ul className="mt-3 list-disc space-y-1 pl-6 text-ink-soft">
            <li>O PDF precisa ter texto selecionável; manuscrito escaneado não é lido.</li>
            <li>A demo usa dados fictícios e o modo demonstração (respostas de exemplo, sem IA externa).</li>
            <li>A decisão final é sempre do professor: o teste sugere, não decide.</li>
          </ul>
        </section>

        <div className="mt-12 border-t border-line pt-6">
          <Link href="/planejar" className={buttonClass({ size: "lg" })}>
            Voltar ao planejamento
          </Link>
        </div>
      </main>
    </>
  );
}