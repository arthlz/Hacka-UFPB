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
        className="mx-auto max-w-6xl px-4 py-10 outline-none sm:px-6 sm:py-14"
      >
        <EntrarForm />
      </main>
    </>
  );
}
