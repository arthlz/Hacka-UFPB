"use client";

import { useCallback, useEffect, useState } from "react";

import {
  ApiRequestError,
  deleteAccount,
  fetchAccount,
  loginAccount,
  logoutAccount,
  registerAccount,
  updateAccount,
  type ProfilePatch,
  type RegisterAccountInput,
} from "./api";
import type { TeacherProfile } from "../types/domain";

// A conta fica no servidor; o navegador guarda só o token da sessão e uma
// cópia do perfil para a tela abrir sem esperar a rede.
export type { TeacherProfile };

export const ROLES = [
  { value: "regente", label: "Professor(a) regente" },
  { value: "aee", label: "Professor(a) de AEE ou de apoio" },
  { value: "coordenacao", label: "Coordenação pedagógica" },
  { value: "gestao", label: "Gestão escolar" },
  { value: "outra", label: "Outra função na educação" },
] as const;

export const NETWORKS = [
  { value: "municipal", label: "Municipal" },
  { value: "estadual", label: "Estadual" },
  { value: "federal", label: "Federal" },
  { value: "privada", label: "Privada" },
] as const;

export const STAGES = [
  { value: "infantil", label: "Educação infantil" },
  { value: "iniciais", label: "Anos iniciais (1º ao 5º)" },
  { value: "finais", label: "Anos finais (6º ao 9º)" },
  { value: "medio", label: "Ensino médio" },
  { value: "eja", label: "EJA" },
] as const;

export type Role = (typeof ROLES)[number]["value"];
export type Network = (typeof NETWORKS)[number]["value"];
export type Stage = (typeof STAGES)[number]["value"];

const KEY = "simulador.cadastro.v1";
const TOKEN_KEY = "simulador.sessao.v1";
const DEMO_KEY = "simulador.demo.v1";
const EVENT = "simulador:cadastro";

export class SessionStorageError extends Error {
  constructor() {
    super(
      "Este navegador bloqueou o armazenamento, então a sessão não foi salva. Saia do modo anônimo ou libere os dados do site e tente de novo.",
    );
    this.name = "SessionStorageError";
  }
}

function notify(): void {
  window.dispatchEvent(new Event(EVENT));
}

export function readToken(): string | null {
  try {
    return window.localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function readTeacher(): TeacherProfile | null {
  if (typeof window === "undefined" || !readToken()) return null;
  try {
    const raw = window.localStorage.getItem(KEY);
    if (!raw) return null;
    const value = JSON.parse(raw) as Partial<TeacherProfile>;
    if (!value.name || !value.email || !value.role) return null;
    return {
      name: value.name,
      email: value.email,
      role: value.role,
      school: value.school ?? "",
      network: value.network ?? "",
      stages: value.stages ?? [],
      subjects: value.subjects ?? "",
      created_at: value.created_at ?? new Date().toISOString(),
    };
  } catch {
    return null;
  }
}

export function saveTeacher(profile: TeacherProfile): boolean {
  try {
    window.localStorage.setItem(KEY, JSON.stringify(profile));
    notify();
    return true;
  } catch {
    return false;
  }
}

export function saveSession(token: string, profile: TeacherProfile): void {
  try {
    window.localStorage.setItem(TOKEN_KEY, token);
    window.localStorage.setItem(KEY, JSON.stringify(profile));
    window.localStorage.removeItem(DEMO_KEY);
  } catch {
    try {
      window.localStorage.removeItem(TOKEN_KEY);
    } catch {
      // o armazenamento já recusou a escrita
    }
    throw new SessionStorageError();
  }
  validatedToken = token;
  notify();
}

function removeDemo(): void {
  try {
    window.localStorage.removeItem(DEMO_KEY);
  } catch {
    // sem armazenamento não há atalho para limpar
  }
}

export function clearSession(): void {
  validatedToken = null;
  try {
    window.localStorage.removeItem(TOKEN_KEY);
    window.localStorage.removeItem(KEY);
  } catch {
    // sem armazenamento não há sessão para limpar
  }
  notify();
}

/** Atalho da demonstração: entra no planejamento sem conta. */
export function enterDemo(): void {
  try {
    window.localStorage.setItem(DEMO_KEY, "1");
  } catch {
    // sem armazenamento a guarda do /planejar continua pedindo a tela de entrar
  }
  notify();
}

export function inDemo(): boolean {
  try {
    return window.localStorage.getItem(DEMO_KEY) === "1";
  } catch {
    return false;
  }
}

export async function signIn(
  email: string,
  password: string,
): Promise<TeacherProfile> {
  const session = await loginAccount({ email, password });
  saveSession(session.token, session.profile);
  return session.profile;
}

export async function signUp(
  input: RegisterAccountInput,
): Promise<TeacherProfile> {
  const session = await registerAccount(input);
  saveSession(session.token, session.profile);
  return session.profile;
}

export async function updateTeacher(
  patch: ProfilePatch,
): Promise<TeacherProfile> {
  const token = readToken();
  if (!token) {
    throw new ApiRequestError(
      { code: "UNAUTHORIZED", message: "Entre na sua conta para continuar." },
      401,
      "",
    );
  }
  const profile = await updateAccount(token, patch);
  saveTeacher(profile);
  return profile;
}

export async function signOut(): Promise<void> {
  const token = readToken();
  clearSession();
  removeDemo();
  notify();
  if (!token) return;
  try {
    await logoutAccount(token);
  } catch {
    // a sessão local já foi limpa; o token expira sozinho no servidor
  }
}

export async function removeAccount(): Promise<void> {
  const token = readToken();
  if (!token) {
    throw new ApiRequestError(
      { code: "UNAUTHORIZED", message: "Entre na sua conta para continuar." },
      401,
      "",
    );
  }
  await deleteAccount(token);
  clearSession();
  removeDemo();
  notify();
}

let validating: Promise<void> | null = null;
let validatedToken: string | null = null;

/** Confere o token uma vez por carregamento; um 401 derruba a sessão local. */
function validateSession(): Promise<void> {
  const token = readToken();
  if (!token) {
    validatedToken = null;
    return Promise.resolve();
  }
  if (validatedToken === token) return Promise.resolve();
  if (validating) return validating;
  validating = fetchAccount(token)
    .then((profile) => {
      saveTeacher(profile);
      validatedToken = token;
    })
    .catch((error) => {
      if (error instanceof ApiRequestError && error.status === 401) {
        clearSession();
      }
    })
    .finally(() => {
      validating = null;
    });
  return validating;
}

export function firstName(profile: TeacherProfile): string {
  return profile.name.trim().split(/\s+/)[0] ?? profile.name;
}

export function useTeacher() {
  const [teacher, setTeacher] = useState<TeacherProfile | null>(null);
  const [demo, setDemo] = useState(false);
  const [ready, setReady] = useState(false);

  const sync = useCallback(() => {
    setTeacher(readTeacher());
    setDemo(inDemo());
    setReady(true);
  }, []);

  useEffect(() => {
    sync();
    void validateSession();
    window.addEventListener(EVENT, sync);
    window.addEventListener("storage", sync);
    return () => {
      window.removeEventListener(EVENT, sync);
      window.removeEventListener("storage", sync);
    };
  }, [sync]);

  return { teacher, ready, demo };
}
