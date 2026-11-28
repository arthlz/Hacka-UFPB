"use client";

import { ShieldAlert } from "lucide-react";

export function RejectedIdeasBox({ ideas }: { ideas: string[] }) {
  if (!ideas.length) return null;
  return (
    <aside
      className="rounded-card border border-amber-300 bg-amber-50 p-4"
      aria-label="Sugestões vetadas pelo Juiz"
    >
      <h3 className="flex items-center gap-2 text-sm font-semibold text-amber-950">
        <ShieldAlert aria-hidden="true" className="h-5 w-5" />
        Sugestões utópicas vetadas pelo Juiz
      </h3>
      <p className="mt-1 text-sm text-amber-950">
        O motivo é físico: o recurso não existe nesta sala. Nada foi “adaptado no
        papel” sem alternativa executável.
      </p>
      <ul className="mt-2 list-disc space-y-1 pl-5 text-sm text-amber-950">
        {ideas.map((idea) => (
          <li key={idea}>{idea}</li>
        ))}
      </ul>
    </aside>
  );
}
