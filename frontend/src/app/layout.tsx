import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";

import "@fontsource-variable/schibsted-grotesk/wght.css";
import "@fontsource-variable/atkinson-hyperlegible-next/wght.css";
import "./globals.css";

const DESCRIPTION =
  "Envie o PDF da aula e descreva a sala. Alunos simulados a partir de provas corrigidas mostram, página por página, onde travam e o que fazer com o que a sala tem.";

export const metadata: Metadata = {
  metadataBase: new URL(process.env.NEXT_PUBLIC_SITE_URL ?? "https://isaila.vercel.app"),
  title: {
    default: "Isaila: teste a aula antes de dar a aula",
    template: "%s | Isaila",
  },
  description: DESCRIPTION,
  applicationName: "Isaila",
  openGraph: {
    type: "website",
    locale: "pt_BR",
    siteName: "Isaila",
    title: "Isaila: teste a aula antes de dar a aula",
    description: DESCRIPTION,
  },
  twitter: { card: "summary_large_image" },
};

export const viewport: Viewport = {
  // A cor da mesa: a barra do navegador continua a página.
  themeColor: "#F3F5F1",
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
