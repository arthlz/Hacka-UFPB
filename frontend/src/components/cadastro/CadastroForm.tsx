"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useId, useRef, useState, type FormEvent } from "react";

import { ApiRequestError } from "../../lib/api";
import {
  NETWORKS,
  ROLES,
  STAGES,
  SessionStorageError,
  removeAccount,
  signOut,
  signUp,
  updateTeacher,
  useTeacher,
  type Network,
  type Role,
  type Stage,
} from "../../lib/teacher";
import { GuestLink } from "../auth/GuestLink";
import { Button, buttonClass } from "../ui/Button";

interface Values {
  name: string;
  email: string;
  password: string;
  role: Role | "";
  school: string;
  network: Network | "";
  stages: Stage[];
  subjects: string;
}

type Field = "name" | "email" | "password" | "role";

const EMPTY: Values = {
  name: "",
  email: "",
  password: "",
  role: "",
  school: "",
  network: "",
  stages: [],
  subjects: "",
};

function validate(
  values: Values,
  editing: boolean,
): Partial<Record<Field, string>> {
  const errors: Partial<Record<Field, string>> = {};
  if (values.name.trim().length < 2) {
    errors.name = "Escreva como podemos chamar você.";
  }
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(values.email.trim())) {
    errors.email = "Confira o e-mail: falta o @ ou o final, como .com ou .br.";
  }
  if (!editing && values.password.length < 8) {
    errors.password = "A senha precisa ter pelo menos 8 caracteres.";
  }
  if (!values.role) {
    errors.role = "Escolha a função mais próxima da sua.";
  }
  return errors;
}

export function CadastroForm() {
  const router = useRouter();
  const { teacher, ready } = useTeacher();
  const base = useId();
  const [values, setValues] = useState<Values>(EMPTY);
  const [errors, setErrors] = useState<Partial<Record<Field, string>>>({});
  const [formError, setFormError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);
  const [confirmingDelete, setConfirmingDelete] = useState(false);
  const [deleted, setDeleted] = useState(false);
  const prefilled = useRef(false);
  const nameRef = useRef<HTMLInputElement>(null);
  const emailRef = useRef<HTMLInputElement>(null);
  const passwordRef = useRef<HTMLInputElement>(null);
  const roleRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (!ready || prefilled.current) return;
    prefilled.current = true;
    if (teacher) {
      setValues({
        name: teacher.name,
        email: teacher.email,
        role: teacher.role,
        password: "",
        school: teacher.school,
        network: teacher.network,
        stages: teacher.stages,
        subjects: teacher.subjects,
      });
    }
  }, [ready, teacher]);

  const editing = Boolean(teacher);
  const set = <K extends keyof Values>(key: K, value: Values[K]) =>
    setValues((current) => ({ ...current, [key]: value }));
  const check = (field: Field) =>
    setErrors((current) => ({
      ...current,
      [field]: validate(values, editing)[field],
    }));

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    setFormError(null);
    const found = validate(values, editing);
    setErrors(found);
    if (found.name) return nameRef.current?.focus();
    if (found.email) return emailRef.current?.focus();
    if (found.password) return passwordRef.current?.focus();
    if (found.role) return roleRef.current?.focus();

    setSaving(true);
    try {
      if (editing) {
        await updateTeacher({
          name: values.name.trim(),
          role: values.role as Role,
          school: values.school.trim(),
          network: values.network,
          stages: values.stages,
          subjects: values.subjects.trim(),
        });
      } else {
        await signUp({
          name: values.name.trim(),
          email: values.email.trim(),
          password: values.password,
          role: values.role as Role,
          school: values.school.trim(),
          network: values.network,
          stages: values.stages,
          subjects: values.subjects.trim(),
        });
      }
      router.push("/planejar");
    } catch (failure) {
      setFormError(
        failure instanceof ApiRequestError || failure instanceof SessionStorageError
          ? failure.message
          : "Não foi possível salvar agora. Confira a conexão e tente de novo.",
      );
      setSaving(false);
    }
  };

  const leave = async () => {
    await signOut();
    router.push("/");
  };

  const remove = async () => {
    setFormError(null);
    setSaving(true);
    try {
      await removeAccount();
      setConfirmingDelete(false);
      setDeleted(true);
    } catch (failure) {
      setFormError(
        failure instanceof ApiRequestError
          ? failure.message
          : "Não foi possível apagar a conta agora. Confira a conexão e tente de novo.",
      );
      setSaving(false);
    }
  };

  const id = (name: string) => `${base}-${name}`;

  if (!ready) {
    return (
      <p className="text-ink-soft" aria-live="polite">
        Abrindo seu cadastro…
      </p>
    );
  }

  if (deleted) {
    return (
      <div className="max-w-xl">
        <h1 className="text-3xl">Conta apagada</h1>
        <p className="mt-4 text-lg text-ink-soft">
          Sua conta e seu cadastro saíram do servidor. As turmas e os alunos
          continuam como estão.
        </p>
        <Link href="/entrar" className={buttonClass({ size: "lg", className: "mt-6" })}>
          Voltar para entrar
        </Link>
      </div>
    );
  }

  return (
    <div className="grid gap-x-16 gap-y-12 lg:grid-cols-2">
      <div className="max-w-xl">
        <h1 className="text-3xl">
          {editing ? "Seu cadastro" : "Crie seu cadastro"}
        </h1>
        <p className="mt-4 text-lg text-ink-soft">
          {editing
            ? "Atualize o que mudou. O planejamento usa estes dados na hora."
            : "Leva um minuto. Em seguida você já entra no planejamento da aula."}
        </p>
        {editing ? null : (
          <p className="mt-2 text-sm text-ink-soft">
            Já tem conta?{" "}
            <Link href="/entrar" className="font-semibold">
              Entrar
            </Link>
            .
          </p>
        )}

        <form noValidate onSubmit={submit} className="mt-8 space-y-10">
          <fieldset className="space-y-5">
            <legend className="text-xl font-semibold">Sobre você</legend>

            <div>
              <label htmlFor={id("name")} className="field-label">
                Como podemos chamar você?
              </label>
              <input
                ref={nameRef}
                id={id("name")}
                name="name"
                autoComplete="name"
                value={values.name}
                onChange={(event) => set("name", event.target.value)}
                onBlur={() => check("name")}
                aria-invalid={Boolean(errors.name)}
                aria-describedby={errors.name ? id("name-error") : id("name-help")}
                className="field"
              />
              {errors.name ? (
                <p id={id("name-error")} className="mt-1.5 text-sm font-semibold text-mark-deep">
                  {errors.name}
                </p>
              ) : (
                <p id={id("name-help")} className="mt-1.5 text-sm text-ink-soft">
                  Aparece no planejamento e nos planos que você imprimir.
                </p>
              )}
            </div>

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
                value={values.email}
                readOnly={editing}
                aria-readonly={editing || undefined}
                onChange={(event) => set("email", event.target.value)}
                onBlur={() => check("email")}
                aria-invalid={Boolean(errors.email)}
                aria-describedby={
                  errors.email
                    ? id("email-error")
                    : editing
                      ? id("email-help")
                      : undefined
                }
                className={editing ? "field bg-paper-dim" : "field"}
              />
              {errors.email ? (
                <p id={id("email-error")} className="mt-1.5 text-sm font-semibold text-mark-deep">
                  {errors.email}
                </p>
              ) : editing ? (
                <p id={id("email-help")} className="mt-1.5 text-sm text-ink-soft">
                  O e-mail da conta não muda por aqui.
                </p>
              ) : null}
            </div>

            {editing ? null : (
              <div>
                <label htmlFor={id("password")} className="field-label">
                  Senha
                </label>
                <input
                  ref={passwordRef}
                  id={id("password")}
                  name="password"
                  type="password"
                  autoComplete="new-password"
                  value={values.password}
                  onChange={(event) => set("password", event.target.value)}
                  onBlur={() => check("password")}
                  aria-invalid={Boolean(errors.password)}
                  aria-describedby={
                    errors.password ? id("password-error") : id("password-help")
                  }
                  className="field"
                />
                {errors.password ? (
                  <p
                    id={id("password-error")}
                    className="mt-1.5 text-sm font-semibold text-mark-deep"
                  >
                    {errors.password}
                  </p>
                ) : (
                  <p id={id("password-help")} className="mt-1.5 text-sm text-ink-soft">
                    Pelo menos 8 caracteres. Ela é guardada embaralhada.
                  </p>
                )}
              </div>
            )}

            <fieldset
              aria-describedby={errors.role ? id("role-error") : undefined}
              aria-invalid={Boolean(errors.role)}
            >
              <legend className="field-label">Sua função</legend>
              <div className="mt-2 divide-y divide-line overflow-hidden rounded-control border border-line-strong bg-sheet">
                {ROLES.map((role, index) => (
                  <label
                    key={role.value}
                    className="flex min-h-12 cursor-pointer items-center gap-3 px-3 py-2 has-[:checked]:bg-board-tint has-[:checked]:font-semibold"
                  >
                    <input
                      ref={index === 0 ? roleRef : undefined}
                      type="radio"
                      name="role"
                      value={role.value}
                      checked={values.role === role.value}
                      onChange={() => {
                        set("role", role.value);
                        setErrors((current) => ({ ...current, role: undefined }));
                      }}
                      className="h-5 w-5"
                    />
                    {role.label}
                  </label>
                ))}
              </div>
              {errors.role ? (
                <p id={id("role-error")} className="mt-1.5 text-sm font-semibold text-mark-deep">
                  {errors.role}
                </p>
              ) : null}
            </fieldset>
          </fieldset>

          <fieldset className="space-y-5">
            <legend className="text-xl font-semibold">
              Onde você trabalha
            </legend>
            <p className="text-sm text-ink-soft">
              Tudo aqui é opcional. Preencha o que ajudar a identificar seus planos.
            </p>

            <div>
              <label htmlFor={id("school")} className="field-label">
                Escola
              </label>
              <input
                id={id("school")}
                name="school"
                autoComplete="organization"
                value={values.school}
                onChange={(event) => set("school", event.target.value)}
                className="field"
              />
            </div>

            <div>
              <label htmlFor={id("network")} className="field-label">
                Rede
              </label>
              <select
                id={id("network")}
                name="network"
                value={values.network}
                onChange={(event) => set("network", event.target.value as Network | "")}
                className="field"
              >
                <option value="">Prefiro não informar</option>
                {NETWORKS.map((network) => (
                  <option key={network.value} value={network.value}>
                    {network.label}
                  </option>
                ))}
              </select>
            </div>

            <fieldset>
              <legend className="field-label">Etapas em que você atua</legend>
              <div className="mt-2 grid gap-x-6 gap-y-1 sm:grid-cols-2">
                {STAGES.map((stage) => (
                  <label
                    key={stage.value}
                    className="flex min-h-11 cursor-pointer items-center gap-3"
                  >
                    <input
                      type="checkbox"
                      checked={values.stages.includes(stage.value)}
                      onChange={(event) =>
                        set(
                          "stages",
                          event.target.checked
                            ? [...values.stages, stage.value]
                            : values.stages.filter((item) => item !== stage.value),
                        )
                      }
                      className="h-5 w-5"
                    />
                    {stage.label}
                  </label>
                ))}
              </div>
            </fieldset>

            <div>
              <label htmlFor={id("subjects")} className="field-label">
                Componentes curriculares ou área
              </label>
              <input
                id={id("subjects")}
                name="subjects"
                value={values.subjects}
                onChange={(event) => set("subjects", event.target.value)}
                aria-describedby={id("subjects-help")}
                className="field"
              />
              <p id={id("subjects-help")} className="mt-1.5 text-sm text-ink-soft">
                Por exemplo: Matemática e Ciências, ou sala de recursos.
              </p>
            </div>
          </fieldset>

          {formError ? (
            <p role="alert" className="notice notice-error">
              {formError}
            </p>
          ) : null}

          <div className="flex flex-wrap items-center gap-3">
            <Button type="submit" size="lg" isLoading={saving}>
              {editing ? "Salvar cadastro" : "Criar cadastro"}
            </Button>
            {editing ? (
              <Link href="/planejar" className={buttonClass({ variant: "ghost", size: "lg" })}>
                Voltar ao planejamento
              </Link>
            ) : (
              <GuestLink
                href="/planejar"
                className={buttonClass({ variant: "ghost", size: "lg" })}
              >
                Entrar sem cadastro
              </GuestLink>
            )}
          </div>
        </form>

        {editing ? (
          <div className="mt-12 space-y-6 border-t border-line pt-6">
            <Button variant="ghost" onClick={() => void leave()}>
              Sair da conta
            </Button>
            {confirmingDelete ? (
              <div role="group" aria-label="Confirmar exclusão da conta">
                <p className="font-bold">
                  Apagar sua conta? O cadastro sai do servidor. As turmas e os
                  alunos continuam como estão.
                </p>
                <div className="mt-3 flex flex-wrap gap-3">
                  <Button variant="danger" isLoading={saving} onClick={() => void remove()}>
                    Apagar conta
                  </Button>
                  <Button variant="secondary" onClick={() => setConfirmingDelete(false)}>
                    Manter conta
                  </Button>
                </div>
              </div>
            ) : (
              <Button variant="ghost" onClick={() => setConfirmingDelete(true)}>
                Apagar conta
              </Button>
            )}
          </div>
        ) : null}
      </div>

      <aside aria-labelledby={id("dados")} className="on-board w-full max-w-md self-start rounded-frame bg-board-night p-7 text-white sm:p-9 lg:sticky lg:top-24 lg:justify-self-end">
        <h2 id={id("dados")} className="text-xl text-white">
          O que fazemos com estes dados
        </h2>
        <ul className="mt-5 divide-y divide-white/15 text-white/80 [&>li]:py-3.5 [&>li:first-child]:pt-0 [&>li:last-child]:pb-0">
          <li>Seu cadastro fica na sua conta, no servidor do Isaila.</li>
          <li>
            A senha é guardada embaralhada. Ninguém do Isaila consegue ler.
          </li>
          <li>Nada do seu cadastro é enviado a uma IA.</li>
          <li>Você pode sair da conta ou apagá-la nesta mesma página.</li>
        </ul>
      </aside>
    </div>
  );
}
