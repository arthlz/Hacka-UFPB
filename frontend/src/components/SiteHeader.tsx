"use client";

import Link from "next/link";

import { firstName, useTeacher } from "../lib/teacher";
import { ReadingToggle } from "./ReadingToggle";
import { buttonClass } from "./ui/Button";

export function Wordmark() {
  return (
    <Link
      href="/"
      className="group inline-flex items-center gap-2.5 font-display text-lg font-bold leading-none text-ink no-underline"
    >
      <span aria-hidden="true" className="flex h-7 items-end gap-[3px]">
        <span className="h-3 w-[3px] bg-ink" />
        <span className="h-5 w-[3px] bg-ink" />
        <span className="h-7 w-[3px] rotate-[14deg] rounded-full bg-mark" />
        <span className="h-5 w-[3px] bg-ink" />
        <span className="h-3 w-[3px] bg-ink" />
      </span>
      Simulador de Sala de Aula
    </Link>
  );
}

/** Cabeçalho comum. `site` leva às seções da página inicial; `app` é o do planejamento. */
export function SiteHeader({ variant = "site" }: { variant?: "site" | "app" | "form" }) {
  const { teacher, ready } = useTeacher();

  return (
    <header className="border-b border-line bg-paper print:hidden">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-x-6 gap-y-3 px-4 py-4 sm:px-6">
        <Wordmark />
        <nav aria-label="Principal" className="flex flex-wrap items-center gap-x-5 gap-y-2">
          {variant === "site" ? (
            <>
              <a href="#como-funciona" className="hidden text-sm font-bold text-ink no-underline hover:underline md:inline">
                Como funciona
              </a>
              <a href="#duas-salas" className="hidden text-sm font-bold text-ink no-underline hover:underline md:inline">
                A mesma aula em duas salas
              </a>
              <a href="#privacidade" className="hidden text-sm font-bold text-ink no-underline hover:underline md:inline">
                Privacidade
              </a>
            </>
          ) : null}
          <ReadingToggle />
          <Link
            href="/orquestrar"
            className={buttonClass({
              size: "sm",
              variant: "primary",
            })}
          >
            Orquestrar turma e aula
          </Link>
          {!ready ? null : teacher ? (
            <>
              {variant !== "form" ? (
                <Link href="/cadastro" className="text-sm font-bold text-ink">
                  {firstName(teacher)}
                </Link>
              ) : null}
              {variant !== "app" ? (
                <Link href="/planejar" className={buttonClass({ size: "sm" })}>
                  Planejar aula
                </Link>
              ) : null}
            </>
          ) : variant === "form" ? (
            <Link href="/planejar" className="text-sm font-bold text-ink">
              Seguir sem cadastro
            </Link>
          ) : (
            <Link
              href="/cadastro"
              className={buttonClass({
                size: "sm",
                variant: variant === "app" ? "secondary" : "primary",
              })}
            >
              Criar cadastro
            </Link>
          )}
        </nav>
      </div>
    </header>
  );
}
