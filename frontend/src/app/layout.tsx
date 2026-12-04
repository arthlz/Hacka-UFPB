import type { Metadata } from "next";
import type { ReactNode } from "react";

import "@fontsource-variable/schibsted-grotesk/wght.css";
import "@fontsource-variable/atkinson-hyperlegible-next/wght.css";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "Isaila",
    template: "%s | Isaila",
  },
  description:
    "Isaila: teste a aula antes de dar a aula. Alunos simulados leem o material página por página e o plano volta com o que fazer em cada momento, só com o que a sua sala tem.",
};

export default function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="pt-BR">
      <body>
        <a className="skip-link" href="#conteudo">
          Pular para o conteúdo principal
        </a>
        {children}
      </body>
    </html>
  );
}
