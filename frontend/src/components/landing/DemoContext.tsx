"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";

import { SAMPLE_PAGES } from "../../lib/sample";

interface DemoState {
  page: number;
  /** Escolha feita pela pessoa: para o que estiver passando sozinho. */
  setPage: (page: number) => void;
  playing: boolean;
  togglePlay: () => void;
}

const DemoContext = createContext<DemoState | null>(null);

const LAST = SAMPLE_PAGES.length;
// Página em que a apresentação de abertura para: a primeira em que os três alunos travam.
const REST = 3;
const INTRO_STEP_MS = 650;
const PLAY_STEP_MS = 2600;

/**
 * A página escolhida na régua vale para tudo o que mostra a aula de exemplo:
 * a janela do topo, o resumo da página e as duas salas comparadas.
 */
export function DemoProvider({ children }: { children: ReactNode }) {
  const [page, setPageState] = useState(1);
  const [playing, setPlaying] = useState(false);
  const touched = useRef(false);

  // Abertura: a régua anda sozinha da página 1 até a 3, uma vez, para mostrar
  // que é uma linha do tempo. Com movimento reduzido, a página 3 aparece direto.
  useEffect(() => {
    if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
      setPageState(REST);
      return undefined;
    }
    const timers = Array.from({ length: REST - 1 }, (_, index) =>
      window.setTimeout(
        () => {
          if (!touched.current) setPageState(index + 2);
        },
        1300 + index * INTRO_STEP_MS,
      ),
    );
    return () => timers.forEach((timer) => window.clearTimeout(timer));
  }, []);

  useEffect(() => {
    if (!playing) return undefined;
    const timer = window.setTimeout(() => {
      setPageState((current) => {
        if (current >= LAST) {
          setPlaying(false);
          return current;
        }
        return current + 1;
      });
    }, PLAY_STEP_MS);
    return () => window.clearTimeout(timer);
  }, [playing, page]);

  const setPage = useCallback((next: number) => {
    touched.current = true;
    setPlaying(false);
    setPageState(next);
  }, []);

  const togglePlay = useCallback(() => {
    touched.current = true;
    setPlaying((current) => {
      if (!current) setPageState((value) => (value >= LAST ? 1 : value));
      return !current;
    });
  }, []);

  const value = useMemo(
    () => ({ page, setPage, playing, togglePlay }),
    [page, setPage, playing, togglePlay],
  );
  return <DemoContext.Provider value={value}>{children}</DemoContext.Provider>;
}

export function useDemoPage(): DemoState {
  const context = useContext(DemoContext);
  if (!context) {
    throw new Error("useDemoPage precisa estar dentro de DemoProvider.");
  }
  return context;
}
