"use client";

import { useEffect, useRef, useState } from "react";

/**
 * O que a IA recebe de uma observação do professor. Quando o quadro entra na
 * tela, as tarjas cobrem o nome e o CPF e o marca-texto passa pelos substitutos.
 */
export function PrivacyDemo() {
  const ref = useRef<HTMLElement>(null);
  const [armed, setArmed] = useState(false);
  const [seen, setSeen] = useState(false);

  useEffect(() => {
    const node = ref.current;
    if (!node) return undefined;
    // Só esconde as tarjas depois que o script assumiu: sem ele, o quadro fica pronto.
    setArmed(true);
    const observer = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          setSeen(true);
          observer.disconnect();
        }
      },
      { threshold: 0.6 },
    );
    observer.observe(node);
    return () => observer.disconnect();
  }, []);

  return (
    <figure
      ref={ref}
      data-armed={armed || undefined}
      data-seen={seen || undefined}
      className="privacy-demo self-center rounded-frame bg-sheet p-6 shadow-frame sm:p-8"
    >
      <figcaption className="sr-only">
        Exemplo: a observação que você escreve e o texto que a IA recebe
      </figcaption>
      <dl className="space-y-6 text-lg">
        <div>
          <dt className="text-sm font-semibold text-ink-soft">Você escreve</dt>
          <dd className="mt-2 leading-relaxed">
            Estudante: <span aria-hidden="true" className="redact w-24 sm:w-36" />
            <span className="sr-only">(nome completo do aluno)</span>, CPF{" "}
            <span aria-hidden="true" className="redact w-24 sm:w-32" />
            <span className="sr-only">(número do CPF)</span>. Perde o foco depois de 4 linhas de
            texto sem pausa.
          </dd>
        </div>
        <div className="border-t border-line pt-6">
          <dt className="text-sm font-semibold text-ink-soft">A IA recebe</dt>
          <dd className="mt-2 leading-relaxed">
            Estudante: <mark className="stroke">Aluno D</mark>, CPF{" "}
            <mark className="stroke">removido</mark>. Perde o foco depois de 4 linhas de texto sem
            pausa.
          </dd>
        </div>
      </dl>
    </figure>
  );
}
