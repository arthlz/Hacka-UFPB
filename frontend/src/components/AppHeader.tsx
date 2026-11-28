"use client";

import {
  FlaskConical,
  RefreshCw,
  Server,
  ShieldCheck,
  WifiOff,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { health, type HealthResponse } from "../lib/api";
import { Badge } from "./ui/Badge";
import { Button } from "./ui/Button";

const NAV = [
  ["contexto", "A. Sala"],
  ["alunos", "B. Alunos"],
  ["aula", "C. Aula"],
  ["resultado", "D. Resultado"],
] as const;

export function AppHeader() {
  const [data, setData] = useState<HealthResponse | null>(null);
  const [error, setError] = useState(false);
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    try {
      const response = await health();
      setData(response);
      setError(false);
    } catch {
      setError(true);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
    const timer = window.setInterval(() => void load(), 30000);
    return () => window.clearInterval(timer);
  }, [load]);

  const online = Boolean(data?.status === "ok" && !error);
  const demo = data?.checks.llm_provider === "mock";
  const privacyReady = Boolean(data?.checks.privacy_gate_ready);

  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto max-w-6xl px-4 py-5 sm:px-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="eyebrow">Hackathon UFPB · Educação inclusiva</p>
            <h1 className="mt-1 text-xl sm:text-2xl">
              Simulador Agêntico de Sala de Aula
            </h1>
            <p className="muted mt-1 max-w-2xl">
              Teste a aula antes da aula: privacidade local, gêmeo digital da
              turma e plano ancorado no que a sala realmente tem.
            </p>
          </div>
          <div className="flex flex-col items-start gap-2 sm:items-end">
            <div
              className="flex items-center gap-2 text-sm font-semibold text-slate-700"
              aria-live="polite"
            >
              <Server aria-hidden="true" className="h-4 w-4" />
              {loading
                ? "Verificando o backend…"
                : online
                  ? "Backend conectado"
                  : "Backend indisponível"}
            </div>
            <div className="flex flex-wrap gap-2">
              <Badge
                tone={privacyReady ? "success" : "danger"}
                icon={<ShieldCheck aria-hidden="true" className="h-4 w-4" />}
              >
                Privacy Gate Local: {privacyReady ? "Ativo" : "Indisponível"}
              </Badge>
              {demo ? (
                <Badge
                  tone="info"
                  icon={<FlaskConical aria-hidden="true" className="h-4 w-4" />}
                >
                  Modo demonstração
                </Badge>
              ) : null}
              {!online && !loading ? (
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => void load()}
                  icon={<RefreshCw aria-hidden="true" className="h-4 w-4" />}
                >
                  Tentar novamente
                </Button>
              ) : null}
            </div>
            {error && !loading ? (
              <span className="flex items-center gap-1 text-xs text-red-800">
                <WifiOff aria-hidden="true" className="h-4 w-4" />
                Inicie a API local para carregar a jornada.
              </span>
            ) : null}
          </div>
        </div>
        <nav aria-label="Etapas da jornada" className="mt-4">
          <ul className="flex flex-wrap gap-2">
            {NAV.map(([id, label]) => (
              <li key={id}>
                <a
                  href={`#${id}`}
                  className="inline-flex min-h-9 items-center rounded-badge border border-slate-200 px-3 text-xs font-semibold text-slate-700 no-underline hover:border-indigo-300 hover:text-indigo-800"
                >
                  {label}
                </a>
              </li>
            ))}
          </ul>
        </nav>
      </div>
    </header>
  );
}
