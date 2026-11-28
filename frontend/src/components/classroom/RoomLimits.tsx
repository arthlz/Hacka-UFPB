"use client";

import { Ban } from "lucide-react";

import { RULE_LABELS } from "../../lib/labels";
import { Skeleton } from "../ui/Skeleton";

/** As regras que o plano precisa respeitar nesta sala, em palavras de sala de aula. */
export function RoomLimits({
  rules,
  loading = false,
}: {
  rules: string[];
  loading?: boolean;
}) {
  if (loading) {
    return (
      <div className="space-y-2" aria-busy="true">
        {[0, 1, 2].map((item) => (
          <Skeleton key={item} className="h-5 w-56" />
        ))}
      </div>
    );
  }

  if (rules.length === 0) {
    return <p className="muted">Esta sala não impõe nenhum limite ao plano.</p>;
  }

  return (
    <ul className="space-y-1.5 text-sm" aria-label="O que esta sala não permite">
      {rules.map((rule) => (
        <li key={rule} className="flex items-start gap-2">
          <Ban aria-hidden="true" className="mt-0.5 h-4 w-4 shrink-0 text-mark" />
          {RULE_LABELS[rule] ?? rule}
        </li>
      ))}
    </ul>
  );
}
