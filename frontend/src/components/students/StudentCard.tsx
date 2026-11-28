"use client";

import { AlertTriangle, CheckCircle2, CircleDot } from "lucide-react";
import { useId } from "react";

import { cn } from "../../lib/cn";
import type { StudentProfile } from "../../types/domain";
import { Badge } from "../ui/Badge";

function riskOf(student: StudentProfile) {
  const severities = student.gap_map.error_patterns.map((pattern) => pattern.severity);
  if (severities.includes("HIGH")) {
    return { label: "ALTO", tone: "danger" as const, Icon: AlertTriangle };
  }
  if (severities.includes("MEDIUM")) {
    return { label: "MÉDIO", tone: "warning" as const, Icon: CircleDot };
  }
  return { label: "BAIXO", tone: "success" as const, Icon: CheckCircle2 };
}

export function StudentCard({
  student,
  selected,
  onToggle,
}: {
  student: StudentProfile;
  selected: boolean;
  onToggle: () => void;
}) {
  const id = useId();
  const risk = riskOf(student);
  const gaps = student.gap_map.error_patterns.slice(0, 2);
  const RiskIcon = risk.Icon;

  return (
    <article
      className={cn(
        "flex h-full flex-col rounded-card border bg-white p-4 transition-colors",
        selected
          ? "border-indigo-500 ring-2 ring-indigo-200"
          : "border-slate-200",
      )}
    >
      <div className="flex items-start justify-between gap-3">
        <div>
          <h3 className="text-base">{student.pseudonym}</h3>
          <p className="muted mt-0.5">{student.cognitive_profile}</p>
        </div>
        <Badge
          tone={risk.tone}
          icon={<RiskIcon aria-hidden="true" className="h-4 w-4" />}
        >
          Risco {risk.label}
        </Badge>
      </div>

      <div className="mt-3 flex-1">
        <h4 className="text-xs font-semibold uppercase tracking-wide text-slate-600">
          Lacunas prioritárias
        </h4>
        {gaps.length ? (
          <ul className="mt-1 space-y-1 text-sm text-slate-700">
            {gaps.map((gap) => (
              <li key={gap.topic}>• {gap.topic}</li>
            ))}
          </ul>
        ) : (
          <p className="muted mt-1">Sem lacuna registrada.</p>
        )}
      </div>

      <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-slate-600">
        <Badge tone="neutral">
          {student.is_preset ? "Perfil compartilhado" : "Criado ao vivo"}
        </Badge>
        {student.display_label ? <span>{student.display_label}</span> : null}
      </div>

      <label
        htmlFor={id}
        className="mt-4 flex min-h-11 cursor-pointer items-center gap-2 rounded-card border border-slate-200 px-3 py-2 text-sm font-semibold text-slate-800 hover:bg-slate-50"
      >
        <input
          id={id}
          type="checkbox"
          checked={selected}
          onChange={onToggle}
          className="h-5 w-5 rounded border-slate-300"
        />
        Participa desta simulação
      </label>
    </article>
  );
}
