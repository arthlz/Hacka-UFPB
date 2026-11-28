"use client";

import { RULE_LABELS } from "../../lib/labels";
import type { JudgeSynthesisOutput } from "../../types/domain";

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

/**
 * As provas técnicas do teste (tempos, custo, regras aplicadas), recolhidas para
 * não competir com o plano. `?bastidores=1` abre o painel já na chegada.
 */
export function Bastidores({
  plan,
  simulationId,
  defaultOpen = false,
}: {
  plan: JudgeSynthesisOutput;
  simulationId: string;
  defaultOpen?: boolean;
}) {
  const telemetry = plan.telemetry;
  const mode = telemetry.is_fallback
    ? "respostas de reserva (o provedor de IA falhou)"
    : telemetry.provider === "mock"
      ? "demonstração, sem IA externa"
      : telemetry.provider;

  return (
    <details open={defaultOpen} className="border-t border-line pt-3 text-sm print:hidden">
      <summary className="cursor-pointer font-bold text-ink-soft hover:text-ink">
        Bastidores do teste: tempo, custo e regras aplicadas
      </summary>
      <div className="mt-4 grid gap-8 md:grid-cols-2">
        <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-1.5 self-start">
          <dt className="text-ink-soft">Tempo total</dt>
          <dd className="font-bold tabular-nums">{duration(telemetry.total_latency_ms)}</dd>
          <dt className="text-ink-soft">Retirada de nomes e documentos</dt>
          <dd className="tabular-nums">{duration(telemetry.anonymization_ms)}</dd>
          <dt className="text-ink-soft">Leitura pelos alunos, em paralelo</dt>
          <dd className="tabular-nums">{duration(telemetry.parallel_roleplay_ms)}</dd>
          <dt className="text-ink-soft">Conferência do plano com a sala</dt>
          <dd className="tabular-nums">{duration(telemetry.judge_ms)}</dd>
          <dt className="text-ink-soft">Custo desta aula</dt>
          <dd className="tabular-nums">
            {money(telemetry.estimated_cost_usd, "USD")} (
            {money(telemetry.estimated_cost_brl, "BRL")})
          </dd>
          <dt className="text-ink-soft">Modo</dt>
          <dd>{mode}</dd>
          <dt className="text-ink-soft">Identificador do teste</dt>
          <dd className="break-all">{simulationId}</dd>
          <dt className="text-ink-soft">Assinatura da sala</dt>
          <dd className="break-all">{plan.context_fingerprint.slice(0, 12)}</dd>
        </dl>
        <div>
          <p className="text-ink-soft">
            Regras conferidas por código, não só pelo texto da IA (
            {plan.hard_constraints_applied.length}):
          </p>
          <ul className="mt-2 space-y-1">
            {plan.hard_constraints_applied.map((rule) => (
              <li key={rule}>
                {RULE_LABELS[rule] ?? rule}{" "}
                <span className="text-ink-faint">({rule})</span>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </details>
  );
}
