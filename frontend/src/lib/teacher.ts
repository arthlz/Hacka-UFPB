"use client";

import { useCallback, useEffect, useState } from "react";

// Cadastro local: fica só neste navegador. Não há conta nem senha no MVP
// (Spec 04, §13); quando houver backend de contas, este módulo é o ponto de troca.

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

export interface TeacherProfile {
  name: string;
  email: string;
  role: Role;
  school: string;
  network: Network | "";
  stages: Stage[];
  subjects: string;
  createdAt: string;
}

const KEY = "simulador.cadastro.v1";
const EVENT = "simulador:cadastro";

export function readTeacher(): TeacherProfile | null {
  if (typeof window === "undefined") return null;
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
      createdAt: value.createdAt ?? new Date().toISOString(),
    };
  } catch {
    return null;
  }
}

export function saveTeacher(profile: TeacherProfile): boolean {
  try {
    window.localStorage.setItem(KEY, JSON.stringify(profile));
    window.dispatchEvent(new Event(EVENT));
    return true;
  } catch {
    return false;
  }
}

export function clearTeacher(): void {
  try {
    window.localStorage.removeItem(KEY);
  } catch {
    // sem armazenamento disponível não há o que apagar
  }
  window.dispatchEvent(new Event(EVENT));
}

export function firstName(profile: TeacherProfile): string {
  return profile.name.trim().split(/\s+/)[0] ?? profile.name;
}

export function useTeacher() {
  const [teacher, setTeacher] = useState<TeacherProfile | null>(null);
  const [ready, setReady] = useState(false);

  const sync = useCallback(() => {
    setTeacher(readTeacher());
    setReady(true);
  }, []);

  useEffect(() => {
    sync();
    window.addEventListener(EVENT, sync);
    window.addEventListener("storage", sync);
    return () => {
      window.removeEventListener(EVENT, sync);
      window.removeEventListener("storage", sync);
    };
  }, [sync]);

  return { teacher, ready };
}
