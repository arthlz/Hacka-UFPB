"use client";

import { Cpu, DollarSign, Timer, Zap } from "lucide-react";

import type { SimulationTelemetry } from "../../types/domain";
import { Badge } from "../ui/Badge";

function duration(ms: number) {
  return ms >= 1000
    ? `${(ms / 1000).toLocaleString("pt-BR", {
        minimumFractionDigits: 1,
        maximumFractionDigits: 1,
      })} s`
    : `${Math.round(ms)} ms`;
}

function money(value: number, currency: "USD" | "BRL") {
  return value.toLocaleString("pt-BR", {
    style: "currency",
    currency,
    minimumFractionDigits: 2,
    maximumFractionDigits: 4,
  });
}

export function CostTelemetryBadge({
  telemetry,
}: {
  telemetry: SimulationTelemetry;
}) {
  const mode = telemetry.is_fallback
    ? "fallback"
    : telemetry.provider === "mock"
      ? "mock (demonstração)"
      : telemetry.provider;

  return (
    <div
      className="flex flex-wrap items-center gap-x-4 gap-y-2 rounded-card border border-slate-200 bg-slate-50 px-3 py-2 text-xs text-slate-700"
      aria-label="Telemetria de custo e tempo"
    >
      <span className="flex items-center gap-1.5">
        <Timer aria-hidden="true" className="h-3.5 w-3.5" />
        Tempo total: <strong>{duration(telemetry.total_latency_ms)}</strong>
      </span>
      <span className="flex items-center gap-1.5">
        <Zap aria-hidden="true" className="h-3.5 w-3.5" />
        Roleplay: <strong>{duration(telemetry.parallel_roleplay_ms)}</strong>
      </span>
      <span className="flex items-center gap-1.5">
        <Cpu aria-hidden="true" className="h-3.5 w-3.5" />
        Juiz: <strong>{duration(telemetry.judge_ms)}</strong>
      </span>
      <span className="flex items-center gap-1.5">
        <DollarSign aria-hidden="true" className="h-3.5 w-3.5" />
        Custo: <strong>{money(telemetry.estimated_cost_usd, "USD")}</strong>
        <span className="text-slate-500">
          ({money(telemetry.estimated_cost_brl, "BRL")})
        </span>
      </span>
      <Badge tone={telemetry.is_fallback ? "warning" : "info"}>
        Modo: {mode}
      </Badge>
      {telemetry.is_fallback ? <Badge tone="warning">Fallback</Badge> : null}
    </div>
  );
}
