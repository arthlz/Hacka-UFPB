"use client";

import { useCallback, useEffect, useState } from "react";

import type { StudentProfile } from "../types/domain";
import { studentName } from "./labels";

// O nome do aluno fica só neste navegador, como o cadastro do professor.
// O servidor guarda e mostra à IA apenas o pseudônimo ("Aluno D").

const KEY = "simulador.alunos.v1";
const EVENT = "simulador:alunos";

function read(): Record<string, string> {
  try {
    const value = JSON.parse(window.localStorage.getItem(KEY) ?? "{}") as unknown;
    return value && typeof value === "object" ? (value as Record<string, string>) : {};
  } catch {
    return {};
  }
}

function write(names: Record<string, string>) {
  try {
    window.localStorage.setItem(KEY, JSON.stringify(names));
  } catch {
    // sem armazenamento, o nome vale só enquanto a aba estiver aberta
  }
  window.dispatchEvent(new Event(EVENT));
}

export function useStudentNames() {
  const [names, setNames] = useState<Record<string, string>>({});

  useEffect(() => {
    const sync = () => setNames(read());
    sync();
    window.addEventListener(EVENT, sync);
    window.addEventListener("storage", sync);
    return () => {
      window.removeEventListener(EVENT, sync);
      window.removeEventListener("storage", sync);
    };
  }, []);

  const remember = useCallback((id: string, name: string) => {
    const next = { ...read() };
    if (name.trim()) next[id] = name.trim();
    else delete next[id];
    write(next);
  }, []);

  return { names, remember };
}

/** "Lucas (Aluno D)" para quem tem nome guardado aqui; senão, "Aluno D". */
export function friendlyName(
  student: Pick<StudentProfile, "id" | "pseudonym">,
  names: Record<string, string>,
): string {
  const alias = studentName(student.pseudonym);
  const name = names[student.id]?.trim().split(/\s+/)[0];
  return name ? `${name} (${alias})` : alias;
}

/** Só o primeiro nome, ou a letra do pseudônimo, para caber na etiqueta do mapa. */
export function shortName(
  student: Pick<StudentProfile, "id" | "pseudonym">,
  names: Record<string, string>,
): string {
  const name = names[student.id]?.trim().split(/\s+/)[0];
  return name ?? studentName(student.pseudonym).replace(/^Aluno /, "");
}
