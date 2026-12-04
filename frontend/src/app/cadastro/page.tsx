import type { Metadata } from "next";

import { SiteHeader } from "../../components/SiteHeader";
import { CadastroForm } from "../../components/cadastro/CadastroForm";

export const metadata: Metadata = { title: "Cadastro" };

export default function CadastroPage() {
  return (
    <>
      <SiteHeader variant="form" />
      <main id="conteudo" tabIndex={-1} className="wrap py-12 outline-none lg:py-20">
        <CadastroForm />
      </main>
    </>
  );
}
