import type { Metadata } from "next";

import { SiteHeader } from "../../components/SiteHeader";
import { EntrarForm } from "../../components/auth/EntrarForm";

export const metadata: Metadata = { title: "Entrar" };

export default function EntrarPage() {
  return (
    <>
      <SiteHeader variant="auth" />
      <main
        id="conteudo"
        tabIndex={-1}
        className="wrap py-12 outline-none lg:py-20"
      >
        <EntrarForm />
      </main>
    </>
  );
}
