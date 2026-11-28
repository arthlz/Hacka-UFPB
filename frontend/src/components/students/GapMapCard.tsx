"use client";

import { AlertTriangle, CheckCircle2 } from "lucide-react";

import { BARRIER_LABELS, studentName } from "../../lib/labels";
import type { ErrorPattern, TechnicalGapMap } from "../../types/domain";
import { Badge } from "../ui/Badge";

const SEVERITY: Record<string, { label: string; tone: "danger" | "warning" | "success" }> = {
  HIGH: { label: "Dificuldade alta", tone: "danger" },
  MEDIUM: { label: "Dificuldade média", tone: "warning" },
  LOW: { label: "Dificuldade baixa", tone: "success" },
};

function Pattern({ pattern }: { pattern: ErrorPattern }) {
  const severity = SEVERITY[pattern.severity] ?? SEVERITY.MEDIUM;
  return (
    <li className="rounded-card border border-line p-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <span className="flex items-start gap-2 font-bold text-ink">
          <AlertTriangle
            aria-hidden="true"
            className="mt-0.5 h-4 w-4 shrink-0 text-hi-deep"
          />
          {pattern.topic}
        </span>
        <Badge tone={severity.tone}>{severity.label}</Badge>
      </div>
      <p className="muted mt-1">
        Barreira: {BARRIER_LABELS[pattern.barrier_type] ?? pattern.barrier_type}.
        Confiança desta leitura: {Math.round(pattern.confidence * 100)}%.
      </p>
      <ul className="mt-2 space-y-1 text-sm text-ink-soft">
        {pattern.evidence.map((evidence, index) => (
          <li key={`${evidence.question_id}-${index}`}>
            {evidence.question_id ? (
              <strong className="text-ink">{evidence.question_id}: </strong>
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
      className="space-y-4 rounded-card border border-line bg-paper p-4"
      aria-label={`Mapa de lacunas${pseudonym ? ` de ${studentName(pseudonym)}` : ""}`}
    >
      <div>
        <h3 className="text-base">
          Mapa de lacunas{pseudonym ? ` de ${studentName(pseudonym)}` : ""}
        </h3>
        <p className="muted mt-1">
          Vem da prova e da sua observação, já sem dados pessoais. É hipótese de
          trabalho, não diagnóstico.
        </p>
      </div>

      <div>
        <h4 className="flex items-center gap-2 text-sm font-bold text-board">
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
        <h4 className="text-sm font-bold text-ink">Padrões de erro</h4>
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
        <h4 className="text-sm font-bold text-ink">
          Apoios recomendados
        </h4>
        <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-ink-soft">
          {gapMap.recommended_scaffolding.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </div>

      {gapMap.extraction_notes.length ? (
        <div className="rounded-card border border-hi-line bg-hi-tint p-3 text-sm text-hi-deep">
          <p className="font-bold">O que não deu para ler</p>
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
