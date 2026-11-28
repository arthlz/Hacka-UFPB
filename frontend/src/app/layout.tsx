import type { Metadata } from "next";
import type { ReactNode } from "react";

import "@fontsource-variable/besley/wght.css";
import "@fontsource-variable/atkinson-hyperlegible-next/wght.css";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "Simulador de Sala de Aula",
    template: "%s | Simulador de Sala de Aula",
  },
  description:
    "Descubra onde a aula trava antes de entrar na sala: um plano por página, feito só com o que a sua sala tem.",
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
