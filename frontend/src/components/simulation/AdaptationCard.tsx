"use client";

import {
  CheckCircle2,
  Clock3,
  LifeBuoy,
  Target,
  Wrench,
} from "lucide-react";

import { RESOURCE_LABELS } from "../../lib/labels";
import type { MicroAdaptation } from "../../types/domain";
import { Badge } from "../ui/Badge";

export function AdaptationCard({ adaptation }: { adaptation: MicroAdaptation }) {
  return (
    <article className="rounded-card border border-indigo-200 bg-indigo-50/40 p-3">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <h4 className="text-sm font-semibold text-slate-950">
          {adaptation.action_title}
        </h4>
        <div className="flex flex-wrap gap-1.5">
          <Badge tone={adaptation.priority === "MUST" ? "danger" : "info"}>
            {adaptation.priority}
          </Badge>
          {adaptation.estimated_extra_prep_minutes > 0 ? (
            <Badge tone="neutral">
              <Clock3 aria-hidden="true" className="h-3.5 w-3.5" />
              +{adaptation.estimated_extra_prep_minutes} min
            </Badge>
          ) : null}
        </div>
      </div>

      <dl className="mt-2 space-y-2 text-sm text-slate-700">
        <div className="flex gap-2">
          <Target
            aria-hidden="true"
            className="mt-0.5 h-4 w-4 shrink-0 text-indigo-700"
          />
          <div>
            <dt className="sr-only">Alvo</dt>
            <dd>
              <span className="font-semibold text-slate-900">Alvo: </span>
              {adaptation.target_pseudonyms.join(", ") || "TURMA"}
            </dd>
          </div>
        </div>
        <div className="flex gap-2">
          <Wrench
            aria-hidden="true"
            className="mt-0.5 h-4 w-4 shrink-0 text-indigo-700"
          />
          <div>
            <dt className="sr-only">Recursos</dt>
            <dd>
              <span className="font-semibold text-slate-900">Recursos: </span>
              {adaptation.required_resources.length
                ? adaptation.required_resources
                    .map((resource) => RESOURCE_LABELS[resource] ?? resource)
                    .join(", ")
                : "nenhum recurso extra"}
              {adaptation.uses_only_allowed_resources ? (
                <Badge tone="success" className="ml-2">
                  Permitidos na sala
                </Badge>
              ) : (
                <Badge tone="danger" className="ml-2">
                  Recurso indisponível
                </Badge>
              )}
            </dd>
          </div>
        </div>
        <div className="flex gap-2">
          <CheckCircle2
            aria-hidden="true"
            className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700"
          />
          <div>
            <dt className="sr-only">Critério de sucesso</dt>
            <dd>
              <span className="font-semibold text-slate-900">
                Critério de sucesso:{" "}
              </span>
              {adaptation.success_criterion || "não definido — revisar antes da aula"}
            </dd>
          </div>
        </div>
        <div className="flex gap-2">
          <LifeBuoy
            aria-hidden="true"
            className="mt-0.5 h-4 w-4 shrink-0 text-amber-700"
          />
          <div>
            <dt className="sr-only">Plano B</dt>
            <dd>
              <span className="font-semibold text-slate-900">Se faltar: </span>
              {adaptation.fallback_if_unavailable || "recurso garantido no quadro"}
            </dd>
          </div>
        </div>
      </dl>

      <p className="mt-3 rounded-card bg-white p-2 text-sm text-slate-800">
        {adaptation.concrete_instruction}
      </p>
    </article>
  );
}
