"use client";

import { AlertTriangle, ShieldCheck } from "lucide-react";
import type { ReactNode } from "react";

import type { ExamPreviewPage } from "../../lib/api";
import type {
  AnonymizationResult,
  PiiEntityMatch,
} from "../../types/domain";
import { TEXT_QUALITY_LABELS } from "../../lib/labels";
import { Badge } from "../ui/Badge";

const ENTITY_LABELS: Record<string, [string, string]> = {
  PERSON: ["nome", "nomes"],
  CPF: ["CPF", "CPFs"],
  SCHOOL_ID: ["matrícula", "matrículas"],
  EMAIL: ["e-mail", "e-mails"],
  PHONE: ["telefone", "telefones"],
  ORG: ["instituição", "instituições"],
  ADDRESS: ["endereço", "endereços"],
  DATE_OF_BIRTH: ["nascimento", "nascimentos"],
  OTHER: ["outro dado", "outros dados"],
};

function countLabel(type: string, count: number) {
  const labels = ENTITY_LABELS[type] ?? [type, type];
  return `${count} ${labels[count === 1 ? 0 : 1]}`;
}

function EntityCounts({ counts }: { counts: Record<string, number> }) {
  const entries = Object.entries(counts);
  if (!entries.length) return <span className="muted">Nenhum dado pessoal encontrado.</span>;
  return (
    <ul className="flex flex-wrap gap-2" aria-label="Dados retirados">
      {entries.map(([type, count]) => (
        <li key={type}>
          <Badge tone="warning">
            {countLabel(type, count)}
          </Badge>
        </li>
      ))}
    </ul>
  );
}

function TokenizedText({
  text,
  entities,
}: {
  text: string;
  entities: PiiEntityMatch[];
}) {
  const sorted = [...entities]
    .filter(
      (entity) =>
        entity.sanitized_span[0] >= 0 &&
        entity.sanitized_span[1] <= text.length &&
        entity.sanitized_span[0] < entity.sanitized_span[1],
    )
    .sort((a, b) => a.sanitized_span[0] - b.sanitized_span[0]);
  const parts: ReactNode[] = [];
  let cursor = 0;
  for (const [index, entity] of sorted.entries()) {
    const [start, end] = entity.sanitized_span;
    if (start < cursor) continue;
    if (start > cursor) parts.push(text.slice(cursor, start));
    parts.push(
      <mark
        key={`${entity.replacement_token}-${index}`}
        className="px-1 font-bold"
      >
        {text.slice(start, end)}
      </mark>,
    );
    cursor = end;
  }
  if (cursor < text.length) parts.push(text.slice(cursor));
  return <p className="whitespace-pre-wrap break-words">{parts}</p>;
}

function DiffColumns({
  left,
  right,
  rightEntities,
}: {
  left: string;
  right: string;
  rightEntities: PiiEntityMatch[];
}) {
  return (
    <div className="grid gap-3 md:grid-cols-2">
      <div className="rounded-card border border-line bg-paper p-3">
        <h5 className="text-sm font-bold text-ink">O que você enviou, com os dados cobertos</h5>
        <p className="mt-2 whitespace-pre-wrap break-words text-sm text-ink">
          {left}
        </p>
      </div>
      <div className="rounded-card border border-board-line bg-sheet p-3">
        <h5 className="text-sm font-bold text-board">
          O que a IA vai ler
        </h5>
        <div className="mt-2 text-sm text-ink">
          <TokenizedText text={right} entities={rightEntities} />
        </div>
      </div>
    </div>
  );
}

export function PrivacyDiffViewer({
  privacy,
  pages,
}: {
  privacy: AnonymizationResult;
  pages: ExamPreviewPage[];
}) {
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <ShieldCheck aria-hidden="true" className="h-5 w-5 text-board" />
          <span className="text-sm font-bold text-ink">
            Conferência feita neste computador. Nada foi enviado ainda.
          </span>
        </div>
      </div>

      {privacy.requires_human_review ? (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-card border border-hi-line bg-hi-tint p-3 text-sm text-hi-deep"
        >
          <AlertTriangle aria-hidden="true" className="mt-0.5 h-5 w-5 shrink-0" />
          <div>
            <p className="font-bold">Confira com atenção antes de seguir.</p>
            <ul className="mt-1 list-disc space-y-1 pl-5">
              {privacy.residual_risk_notes.map((note) => (
                <li key={note}>{note}</li>
              ))}
            </ul>
          </div>
        </div>
      ) : null}

      <section aria-label="O que você observa em sala">
        <h4 className="text-sm font-bold text-ink">
          O que você observa em sala
        </h4>
        <div className="mt-2">
          <DiffColumns
            left={privacy.masked_text ?? privacy.sanitized_text}
            right={privacy.sanitized_text}
            rightEntities={privacy.entities_removed}
          />
        </div>
        <div className="mt-3">
          <EntityCounts counts={privacy.entity_counts} />
        </div>
      </section>

      {pages.length ? (
        <section aria-label="Páginas da prova" className="space-y-3">
          <h4 className="text-sm font-bold text-ink">Prova do aluno</h4>
          {pages.map((page) => (
            <div
              key={page.page_index}
              className="rounded-card border border-line p-3"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h5 className="text-sm font-bold text-ink">
                  Página {page.page_index}
                </h5>
                <div className="flex flex-wrap gap-2">
                  <Badge tone={page.text_quality === "GOOD" ? "success" : "warning"}>
                    {TEXT_QUALITY_LABELS[page.text_quality] ?? page.text_quality}
                  </Badge>
                  {page.has_pii_header ? (
                    <Badge tone="warning">Cabeçalho com dados do aluno descartado</Badge>
                  ) : null}
                </div>
              </div>
              <div className="mt-3">
                <DiffColumns
                  left={
                    page.entities_removed.length
                      ? page.entities_removed
                          .map((entity) => entity.masked_preview)
                          .join(", ")
                      : "Nenhum dado pessoal nesta página."
                  }
                  right={page.sanitized_text}
                  rightEntities={page.entities_removed}
                />
              </div>
              <div className="mt-3">
                <EntityCounts counts={page.entity_counts} />
              </div>
            </div>
          ))}
        </section>
      ) : null}

      <p className="text-xs text-ink-soft">
        Os dados originais nunca são enviados à IA.
      </p>
    </div>
  );
}
