"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { cn } from "../lib/cn";
import { firstName, useTeacher } from "../lib/teacher";
import { GuestLink } from "./auth/GuestLink";
import { ReadingToggle } from "./ReadingToggle";
import { buttonClass } from "./ui/Button";

/** A marca: a régua da aula, com o risco vermelho de quem trava. */
export function Wordmark({ tone = "ink" }: { tone?: "ink" | "light" }) {
  const bar = tone === "light" ? "bg-white" : "bg-ink";
  return (
    <Link
      href="/"
      translate="no"
      className={cn(
        "inline-flex items-center gap-2.5 text-[1.3125rem] font-semibold leading-none tracking-[-0.03em] no-underline",
        tone === "light" ? "text-white" : "text-ink",
      )}
    >
      <span aria-hidden="true" className="flex h-6 items-end gap-[3px]">
        <span className={cn("h-2.5 w-[3px] rounded-[1px]", bar)} />
        <span className={cn("h-4 w-[3px] rounded-[1px]", bar)} />
        <span
          className={cn(
            "h-6 w-[3px] rotate-[14deg] rounded-full",
            tone === "light" ? "bg-hi" : "bg-mark",
          )}
        />
        <span className={cn("h-4 w-[3px] rounded-[1px]", bar)} />
        <span className={cn("h-2.5 w-[3px] rounded-[1px]", bar)} />
      </span>
      Isaila
      <span className="sr-only">, simulador de sala de aula</span>
    </Link>
  );
}

const NAV_LINK =
  "nav-link hidden text-sm font-medium text-ink-soft no-underline hover:text-ink md:inline";

/** Cabeçalho comum. `site` leva às seções da página inicial; `app` é o do planejamento. */
export function SiteHeader({
  variant = "site",
}: {
  variant?: "site" | "app" | "form" | "auth";
}) {
  const { teacher, ready } = useTeacher();
  const [scrolled, setScrolled] = useState(false);

  // O fio de baixo só aparece quando há página rolada atrás do cabeçalho.
  useEffect(() => {
    const update = () => setScrolled(window.scrollY > 8);
    update();
    window.addEventListener("scroll", update, { passive: true });
    return () => window.removeEventListener("scroll", update);
  }, []);

  return (
    <header
      data-scrolled={scrolled || undefined}
      className="site-header sticky top-0 z-40 print:hidden"
    >
      <div className="wrap flex h-[var(--header-h)] items-center justify-between gap-x-6">
        <Wordmark />
        <nav aria-label="Principal" className="flex items-center gap-x-5 lg:gap-x-7">
          {variant === "site" ? (
            <>
              <a href="#como-funciona" className={NAV_LINK}>
                Como funciona
              </a>
              <a href="#duas-salas" className={NAV_LINK}>
                Duas salas
              </a>
              <a href="#privacidade" className={NAV_LINK}>
                Privacidade
              </a>
            </>
          ) : (
            <Link href="/ajuda" className={NAV_LINK}>
              Como usar
            </Link>
          )}
          <ReadingToggle compact />
          {!ready ? (
            <span aria-hidden="true" className="h-10 w-[4.5rem]" />
          ) : teacher ? (
            <>
              {variant !== "form" ? (
                <Link
                  href="/cadastro"
                  className="hidden text-sm font-medium text-ink-soft no-underline hover:text-ink sm:inline"
                >
                  {firstName(teacher)}
                </Link>
              ) : null}
              {variant !== "app" ? (
                <Link href="/planejar" className={buttonClass({ size: "sm" })}>
                  Planejar aula
                </Link>
              ) : null}
            </>
          ) : variant === "auth" ? (
            <GuestLink
              href="/planejar"
              className={buttonClass({ size: "sm", variant: "secondary" })}
            >
              Entrar sem cadastro
            </GuestLink>
          ) : (
            <Link
              href="/entrar"
              className={buttonClass({
                size: "sm",
                variant: variant === "app" ? "secondary" : "primary",
              })}
            >
              Entrar
            </Link>
          )}
        </nav>
      </div>
    </header>
  );
}
