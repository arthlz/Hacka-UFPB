"use client";

import {
  Ban,
  Clock,
  MonitorOff,
  Printer,
  ShieldAlert,
  Stethoscope,
  Tablet,
  Users,
  VolumeX,
  WifiOff,
} from "lucide-react";
import type { LucideIcon } from "lucide-react";

import { Badge } from "../ui/Badge";
import { Skeleton } from "../ui/Skeleton";

interface Rule {
  label: string;
  icon: LucideIcon;
}

const RULES: Record<string, Rule> = {
  NO_INTERNET_APPS: { label: "Sem apps online", icon: WifiOff },
  NO_PROJECTOR_VISUAL: { label: "Sem projeção", icon: MonitorOff },
  NO_INDIVIDUAL_DEVICES: {
    label: "Sem tablets ou celulares individuais",
    icon: Tablet,
  },
  NO_PRINT_WITHOUT_HANDOUTS: {
    label: "Sem impressão sem cópia disponível",
    icon: Printer,
  },
  NO_AUDIO_WITHOUT_SYSTEM: {
    label: "Sem áudio sem caixa de som",
    icon: VolumeX,
  },
  NO_WHITEBOARD: { label: "Sem quadro branco", icon: Ban },
  NO_SPECIALIST_REQUIRED: {
    label: "Sem encaminhamento a especialista",
    icon: Stethoscope,
  },
  NO_NEW_MEDICAL_DIAGNOSIS: {
    label: "Sem novo diagnóstico médico",
    icon: ShieldAlert,
  },
  TIME_BUDGET: { label: "O plano precisa caber na aula", icon: Clock },
  QUIET_ROOM_REQUIRED: {
    label: "Sem sala silenciosa fora da aula",
    icon: VolumeX,
  },
  NO_LONG_1ON1: { label: "Sem 1-a-1 > 2 min", icon: Users },
};

export function ConstraintsBadges({
  rules,
  fingerprint,
  loading = false,
}: {
  rules: string[];
  fingerprint: string | null;
  loading?: boolean;
}) {
  if (loading) {
    return (
      <div className="flex flex-wrap gap-2" aria-busy="true">
        {[0, 1, 2].map((item) => (
          <Skeleton key={item} className="h-8 w-40 rounded-badge" />
        ))}
      </div>
    );
  }

  return (
    <div>
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-sm font-semibold text-slate-800">
          Constraints ativas
        </span>
        <code
          className="rounded bg-slate-100 px-2 py-1 text-xs text-slate-700"
          title={fingerprint ?? undefined}
        >
          fingerprint: {fingerprint ? fingerprint.slice(0, 12) : "—"}
        </code>
      </div>
      <ul className="mt-3 flex flex-wrap gap-2" aria-label="Regras ativas da sala">
        {rules.map((rule) => {
          const meta = RULES[rule] ?? { label: rule, icon: Ban };
          const Icon = meta.icon;
          return (
            <li key={rule}>
              <Badge tone="warning" icon={<Icon aria-hidden="true" className="h-4 w-4" />}>
                {meta.label}
              </Badge>
            </li>
          );
        })}
      </ul>
      {rules.length === 0 ? (
        <p className="muted mt-2">Nenhuma restrição específica para esta sala.</p>
      ) : null}
    </div>
  );
}
