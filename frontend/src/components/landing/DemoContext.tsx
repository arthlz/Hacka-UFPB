"use client";

import { createContext, useContext, useMemo, useState, type ReactNode } from "react";

interface DemoState {
  page: number;
  setPage: (page: number) => void;
}

const DemoContext = createContext<DemoState | null>(null);

/**
 * A página escolhida na régua vale para tudo o que mostra a aula de exemplo:
 * a sala do topo, o resumo da página e as duas salas comparadas.
 */
export function DemoProvider({ children }: { children: ReactNode }) {
  const [page, setPage] = useState(3);
  const value = useMemo(() => ({ page, setPage }), [page]);
  return <DemoContext.Provider value={value}>{children}</DemoContext.Provider>;
}

export function useDemoPage(): DemoState {
  const context = useContext(DemoContext);
  if (!context) {
    throw new Error("useDemoPage precisa estar dentro de DemoProvider.");
  }
  return context;
}
