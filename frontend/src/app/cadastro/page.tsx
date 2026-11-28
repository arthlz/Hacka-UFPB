import type { Metadata } from "next";

import { SiteHeader } from "../../components/SiteHeader";
import { CadastroForm } from "../../components/cadastro/CadastroForm";

export const metadata: Metadata = { title: "Cadastro" };

export default function CadastroPage() {
  return (
    <>
      <SiteHeader variant="form" />
      <main id="conteudo" tabIndex={-1} className="mx-auto max-w-6xl px-4 py-10 outline-none sm:px-6 sm:py-14">
        <CadastroForm />
      </main>
    </>
  );
}
