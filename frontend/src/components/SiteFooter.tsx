import Link from "next/link";

import { Wordmark } from "./SiteHeader";

const LINKS = [
  { href: "/ajuda", label: "Como usar" },
  { href: "/#privacidade", label: "Privacidade" },
  { href: "/entrar", label: "Entrar" },
  { href: "/cadastro", label: "Criar cadastro" },
];

/** Rodapé das páginas públicas. */
export function SiteFooter() {
  return (
    <footer className="border-t border-line print:hidden">
      <div className="wrap flex flex-col gap-8 py-10 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <Wordmark />
          <p className="mt-4 max-w-sm text-sm text-ink-soft">
            Projeto do Hackathon UFPB de 2026, trilha de educação inclusiva.
          </p>
        </div>
        <nav aria-label="Rodapé">
          <ul className="flex flex-wrap gap-x-7 gap-y-1">
            {LINKS.map((link) => (
              <li key={link.href}>
                <Link
                  href={link.href}
                  className="nav-link inline-flex min-h-11 items-center text-sm font-medium text-ink-soft no-underline hover:text-ink"
                >
                  {link.label}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      </div>
    </footer>
  );
}
