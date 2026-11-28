"use client";

import { RefreshCw, ShieldCheck } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { health, type HealthResponse } from "../lib/api";
import { Button } from "./ui/Button";

/** Estado do serviço em palavras de quem usa: proteção ativa, exemplo ou fora do ar. */
export function ServiceStatus() {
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

  if (loading) {
    return (
      <p className="text-sm text-ink-soft" aria-live="polite">
        Conectando ao Simulador…
      </p>
    );
  }

  if (!online) {
    return (
      <div
        role="alert"
        className="flex flex-wrap items-center gap-3 text-sm text-mark-deep"
      >
        <span className="font-bold">
          O Simulador não respondeu. Nada foi perdido.
        </span>
        <Button
          size="sm"
          variant="secondary"
          onClick={() => void load()}
          icon={<RefreshCw aria-hidden="true" className="h-4 w-4" />}
        >
          Tentar de novo
        </Button>
      </div>
    );
  }

  return (
    <p
      className="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm text-ink-soft"
      aria-live="polite"
    >
      <ShieldCheck
        aria-hidden="true"
        className={privacyReady ? "h-5 w-5 text-board" : "h-5 w-5 text-mark"}
      />
      <span className={privacyReady ? "font-bold text-board" : "font-bold text-mark-deep"}>
        {privacyReady
          ? "Nomes e documentos são retirados antes de qualquer IA ler"
          : "A proteção de dados está indisponível. Não envie provas agora"}
      </span>
      {demo ? (
        <span title="Respostas pré-validadas, sem chamada externa.">
          Modo demonstração: respostas de exemplo, sem IA externa.
        </span>
      ) : null}
    </p>
  );
}
