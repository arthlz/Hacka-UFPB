"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useId, useRef, useState, type FormEvent } from "react";

import { ApiRequestError } from "../../lib/api";
import {
  SessionStorageError,
  firstName,
  signIn,
  signOut,
  useTeacher,
} from "../../lib/teacher";
import { Button, buttonClass } from "../ui/Button";
import { GuestLink } from "./GuestLink";

export function EntrarForm() {
  const router = useRouter();
  const { teacher, ready, demo } = useTeacher();
  const base = useId();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const emailRef = useRef<HTMLInputElement>(null);
  const passwordRef = useRef<HTMLInputElement>(null);

  const id = (name: string) => `${base}-${name}`;

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    if (!email.trim() || !password) {
      setError("Preencha o e-mail e a senha para entrar.");
      (email.trim() ? passwordRef : emailRef).current?.focus();
      return;
    }
    setSaving(true);
    try {
      await signIn(email.trim(), password);
      router.push("/planejar");
    } catch (failure) {
      setError(
        failure instanceof ApiRequestError || failure instanceof SessionStorageError
          ? failure.message
          : "Não foi possível entrar agora. Confira a conexão e tente de novo.",
      );
      setSaving(false);
    }
  };

  const leave = async () => {
    setError(null);
    await signOut();
  };

  return (
    <div className="grid gap-x-16 gap-y-12 lg:grid-cols-2">
      <div className="max-w-md">
        <h1 className="text-3xl">Entrar</h1>
        <p className="mt-4 text-lg text-ink-soft">
          Use o e-mail e a senha do seu cadastro para abrir o planejamento.
        </p>

        {!ready ? null : teacher ? (
          <div className="surface mt-8">
            <p>
              Você já está conectado como{" "}
              <strong>{firstName(teacher)}</strong>.
            </p>
            <p className="mt-1 text-sm text-ink-soft">{teacher.email}</p>
            <div className="mt-5 flex flex-wrap gap-3">
              <Link href="/planejar" className={buttonClass({ size: "lg" })}>
                Ir para o planejamento
              </Link>
              <Button variant="secondary" size="lg" onClick={() => void leave()}>
                Entrar com outra conta
              </Button>
            </div>
          </div>
        ) : (
          <>
            {demo ? (
              <p className="notice notice-warn mt-6">
                Você está na demonstração sem cadastro. Criar uma conta guarda
                seu cadastro para as próximas visitas.
              </p>
            ) : null}

            <form noValidate onSubmit={submit} className="mt-8 space-y-5">
              <div>
                <label htmlFor={id("email")} className="field-label">
                  E-mail
                </label>
                <input
                  ref={emailRef}
                  id={id("email")}
                  name="email"
                  type="email"
                  inputMode="email"
                  autoComplete="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  aria-describedby={error ? id("erro") : undefined}
                  className="field"
                />
              </div>

              <div>
                <label htmlFor={id("password")} className="field-label">
                  Senha
                </label>
                <input
                  ref={passwordRef}
                  id={id("password")}
                  name="password"
                  type="password"
                  autoComplete="current-password"
                  value={password}
                  onChange={(event) => setPassword(event.target.value)}
                  aria-describedby={error ? id("erro") : undefined}
                  className="field"
                />
              </div>

              {error ? (
                <p id={id("erro")} role="alert" className="notice notice-error">
                  {error}
                </p>
              ) : null}

              <Button type="submit" size="lg" isLoading={saving} className="w-full sm:w-auto sm:min-w-40">
                Entrar
              </Button>
            </form>

            <p className="mt-8 text-ink-soft">
              Ainda não tem cadastro?{" "}
              <Link href="/cadastro" className="font-semibold">
                Criar cadastro
              </Link>
              .
            </p>
          </>
        )}

        {teacher ? null : (
          <div className="mt-8 border-t border-line pt-6">
            <p className="text-ink-soft">Avaliando o projeto?</p>
            <GuestLink
              href="/planejar"
              className={buttonClass({ variant: "secondary", size: "lg", className: "mt-3" })}
            >
              Entrar sem cadastro
            </GuestLink>
          </div>
        )}
      </div>

      <aside
        aria-labelledby={id("conta")}
        className="on-board w-full max-w-md self-start rounded-frame bg-board-night p-7 text-white sm:p-9 lg:sticky lg:top-24 lg:justify-self-end"
      >
        <h2 id={id("conta")} className="text-xl text-white">
          O que a conta guarda
        </h2>
        <ul className="mt-5 divide-y divide-white/15 text-white/80 [&>li]:py-3.5 [&>li:first-child]:pt-0 [&>li:last-child]:pb-0">
          <li>
            Seu cadastro, para você entrar em outro computador sem preencher de
            novo.
          </li>
          <li>
            A senha é guardada embaralhada. Ninguém do Isaila consegue ler.
          </li>
          <li>Nada do seu cadastro é enviado a uma IA.</li>
          <li>
            A sessão dura 30 dias neste navegador. Você pode sair quando quiser.
          </li>
        </ul>
      </aside>
    </div>
  );
}
