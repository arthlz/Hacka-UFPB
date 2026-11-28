"use client";

import { CheckCircle2 } from "lucide-react";

import { cn } from "../../lib/cn";
import type { ClassroomContext } from "../../types/domain";

export const SCENARIO_A = "cls_restrita";
export const SCENARIO_B = "cls_completa";

const NOISE: Record<string, string> = {
  low: "ruído baixo",
  moderate: "ruído moderado",
  high: "ruído alto",
};

const RESOURCES: Record<string, string> = {
  whiteboard: "quadro",
  printed_handouts: "impresso",
  projector: "projetor",
  internet: "internet",
  individual_tablets: "tablets",
  audio_system: "som",
};

const CARDS = [
  {
    id: SCENARIO_A,
    label: "Cenário A — Escola Sem Recursos",
    hint: "O caso do pitch: 38 alunos, 50 min, só quadro e impresso.",
  },
  {
    id: SCENARIO_B,
    label: "Cenário B — Escola Equipada",
    hint: "Mesma aula, agora com projetor, internet e menos ruído.",
  },
];

function details(room: ClassroomContext | undefined): string {
  if (!room) return "Aguardando a API local";
  const resources = room.available_resources
    .map((resource) => RESOURCES[resource] ?? resource)
    .join(" + ");
  return `${room.duration_minutes} min · ${room.student_count} alunos · ${
    NOISE[room.noise_level] ?? room.noise_level
  } · ${resources}`;
}

export function ClassroomPresetToggle({
  classrooms,
  selectedId,
  onSelect,
  disabled = false,
}: {
  classrooms: ClassroomContext[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  disabled?: boolean;
}) {
  return (
    <div>
      <h3 className="text-base">Cenário da demo</h3>
      <div className="mt-3 grid gap-3 md:grid-cols-2">
        {CARDS.map((card) => {
          const room = classrooms.find((item) => item.id === card.id);
          const selected = selectedId === card.id;
          return (
            <button
              key={card.id}
              type="button"
              aria-pressed={selected}
              disabled={disabled || !room}
              onClick={() => onSelect(card.id)}
              className={cn(
                "min-h-24 rounded-card border p-4 text-left transition-colors disabled:cursor-not-allowed disabled:opacity-60",
                selected
                  ? "border-indigo-600 bg-indigo-50 ring-2 ring-indigo-200"
                  : "border-slate-200 bg-white hover:border-indigo-300",
              )}
            >
              <span className="flex items-start justify-between gap-3">
                <span className="font-semibold text-slate-950">{card.label}</span>
                {selected ? (
                  <CheckCircle2
                    aria-hidden="true"
                    className="h-5 w-5 shrink-0 text-indigo-700"
                  />
                ) : null}
              </span>
              <span className="mt-1 block text-sm text-slate-600">{card.hint}</span>
              <span className="mt-2 block text-xs font-medium text-slate-700">
                {details(room)}
              </span>
              <span className="sr-only">
                {selected ? "Selecionado" : "Selecionar cenário"}
              </span>
            </button>
          );
        })}
      </div>
    </div>
  );
}
