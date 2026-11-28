"use client";

import { AlertTriangle, CheckCircle2 } from "lucide-react";

import type { ErrorPattern, TechnicalGapMap } from "../../types/domain";
import { Badge } from "../ui/Badge";

const SEVERITY: Record<string, { label: string; tone: "danger" | "warning" | "success" }> = {
  HIGH: { label: "ALTO", tone: "danger" },
  MEDIUM: { label: "MÉDIO", tone: "warning" },
  LOW: { label: "BAIXO", tone: "success" },
};

const BARRIERS: Record<string, string> = {
  PREREQUISITE_GAP: "Pré-requisito",
  TEXT_COMPREHENSION: "Compreensão de texto",
  WORKING_MEMORY: "Memória de trabalho",
  SENSORY_OVERLOAD: "Sobrecarga sensorial",
  ATTENTION_REGULATION: "Regulação de atenção",
};

function Pattern({ pattern }: { pattern: ErrorPattern }) {
  const severity = SEVERITY[pattern.severity] ?? SEVERITY.MEDIUM;
  return (
    <li className="rounded-card border border-slate-200 p-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <span className="flex items-start gap-2 font-semibold text-slate-900">
          <AlertTriangle
            aria-hidden="true"
            className="mt-0.5 h-4 w-4 shrink-0 text-amber-700"
          />
          {pattern.topic}
        </span>
        <Badge tone={severity.tone}>{severity.label}</Badge>
      </div>
      <p className="muted mt-1">
        Barreira: {BARRIERS[pattern.barrier_type] ?? pattern.barrier_type} ·
        confiança {Math.round(pattern.confidence * 100)}%
      </p>
      <ul className="mt-2 space-y-1 text-sm text-slate-700">
        {pattern.evidence.map((evidence, index) => (
          <li key={`${evidence.question_id}-${index}`}>
            {evidence.question_id ? (
              <strong className="text-slate-900">{evidence.question_id}: </strong>
            ) : null}
            {evidence.excerpt}
          </li>
        ))}
      </ul>
    </li>
  );
}

export function GapMapCard({
  gapMap,
  pseudonym,
}: {
  gapMap: TechnicalGapMap;
  pseudonym?: string;
}) {
  return (
    <section
      className="space-y-4 rounded-card border border-slate-200 bg-slate-50 p-4"
      aria-label={`Mapa de lacunas${pseudonym ? ` de ${pseudonym}` : ""}`}
    >
      <div>
        <h3 className="text-base">
          Mapa de lacunas{pseudonym ? ` — ${pseudonym}` : ""}
        </h3>
        <p className="muted mt-1">
          Extraído da prova e da observação já sanitizadas. É hipótese de trabalho,
          não diagnóstico.
        </p>
      </div>

      <div>
        <h4 className="flex items-center gap-2 text-sm font-semibold text-emerald-900">
          <CheckCircle2 aria-hidden="true" className="h-4 w-4" />
          Habilidades dominadas
        </h4>
        {gapMap.mastered_skills.length ? (
          <ul className="mt-2 flex flex-wrap gap-2">
            {gapMap.mastered_skills.map((skill) => (
              <li key={skill}>
                <Badge tone="success">{skill}</Badge>
              </li>
            ))}
          </ul>
        ) : (
          <p className="muted mt-2">Nenhuma habilidade confirmada nesta prova.</p>
        )}
      </div>

      <div>
        <h4 className="text-sm font-semibold text-slate-900">Padrões de erro</h4>
        {gapMap.error_patterns.length ? (
          <ul className="mt-2 space-y-2">
            {gapMap.error_patterns.map((pattern, index) => (
              <Pattern key={`${pattern.topic}-${index}`} pattern={pattern} />
            ))}
          </ul>
        ) : (
          <p className="muted mt-2">Nenhum padrão de erro com evidência suficiente.</p>
        )}
      </div>

      <div>
        <h4 className="text-sm font-semibold text-slate-900">
          Apoios recomendados
        </h4>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-slate-700">
          {gapMap.recommended_scaffolding.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </div>

      {gapMap.extraction_notes.length ? (
        <div className="rounded-card border border-amber-200 bg-amber-50 p-3 text-sm text-amber-950">
          <p className="font-semibold">Limitações da extração</p>
          <ul className="mt-1 list-disc space-y-1 pl-5">
            {gapMap.extraction_notes.map((note) => (
              <li key={note}>{note}</li>
            ))}
          </ul>
        </div>
      ) : null}
    </section>
  );
}
