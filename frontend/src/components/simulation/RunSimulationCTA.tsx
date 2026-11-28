"use client";

import {
  AlertTriangle,
  CheckCircle2,
  Play,
  Square,
} from "lucide-react";

import { Button } from "../ui/Button";

export function RunSimulationCTA({
  requirements,
  canRun,
  running,
  onRun,
  onCancel,
}: {
  requirements: Array<{ label: string; ok: boolean }>;
  canRun: boolean;
  running: boolean;
  onRun: () => void;
  onCancel: () => void;
}) {
  return (
    <div className="surface space-y-4">
      <div>
        <h3 className="text-base">Simular aula no gêmeo digital</h3>
        <p className="muted mt-1">
          Quatro etapas reais: Privacy Gate, roleplay paralelo, Juiz com
          constraints e plano acionável.
        </p>
      </div>
      <ul className="space-y-1 text-sm" aria-label="Pré-requisitos da simulação">
        {requirements.map((requirement) => (
          <li key={requirement.label} className="flex items-center gap-2">
            {requirement.ok ? (
              <CheckCircle2
                aria-hidden="true"
                className="h-4 w-4 text-emerald-700"
              />
            ) : (
              <AlertTriangle
                aria-hidden="true"
                className="h-4 w-4 text-amber-700"
              />
            )}
            <span className={requirement.ok ? "text-slate-700" : "text-amber-950"}>
              {requirement.label}
            </span>
          </li>
        ))}
      </ul>
      <div className="flex flex-wrap gap-2">
        <Button
          onClick={onRun}
          disabled={!canRun || running}
          icon={<Play aria-hidden="true" className="h-4 w-4" />}
        >
          {running ? "Simulação em andamento…" : "Simular aula no gêmeo digital"}
        </Button>
        {running ? (
          <Button
            variant="danger"
            onClick={onCancel}
            icon={<Square aria-hidden="true" className="h-4 w-4" />}
          >
            Cancelar
          </Button>
        ) : null}
      </div>
      {!canRun ? (
        <p className="text-xs text-slate-600">
          Complete os itens marcados para liberar a simulação.
        </p>
      ) : null}
    </div>
  );
}
