"use client";

import type { SimulationRecord } from "../../lib/api";
import {
  PRIORITY_LABELS,
  RESOURCE_LABELS,
  RULE_LABELS,
  joinList,
  studentName,
} from "../../lib/labels";
import type { ClassroomResource, JudgeSynthesisOutput, MicroAdaptation } from "../../types/domain";
import { LivePeiDrawer } from "../simulation/LivePeiDrawer";

/** Bloco "Materiais": o que separar antes da aula, por recurso da sala, e o PEI de cada aluno. */
export function MaterialsPanel({
  plan,
  simulation,
}: {
  plan: JudgeSynthesisOutput;
  simulation: SimulationRecord;
}) {
  const adaptations = plan.page_by_page_plan.flatMap((page) => page.micro_adaptations);
  const groups = new Map<ClassroomResource | "none", MicroAdaptation[]>();
  for (const adaptation of adaptations) {
    const keys = adaptation.required_resources.length
      ? adaptation.required_resources
      : (["none"] as const);
    for (const key of keys) groups.set(key, [...(groups.get(key) ?? []), adaptation]);
  }
  const prep = adaptations.reduce(
    (total, item) => total + item.estimated_extra_prep_minutes,
    0,
  );
  const room = simulation.classroom;

  return (
    <div className="space-y-10">
      <section aria-labelledby="separar-titulo">
        <h3 id="separar-titulo" className="font-display text-xl font-bold">
          O que separar antes da aula
        </h3>
        <p className="mt-1 max-w-3xl text-ink-soft">
          {adaptations.length === 0
            ? "O plano não pede nenhuma adaptação para esta aula."
            : `${adaptations.length === 1 ? "Uma adaptação" : `${adaptations.length} adaptações`}, ${
                prep ? `cerca de ${prep} min de preparo` : "sem preparo extra"
              }. Tudo usa só o que a sala tem: ${
                room.available_resources.length
                  ? joinList(
                      room.available_resources.map((item) => RESOURCE_LABELS[item].toLowerCase()),
                    )
                  : "nenhum recurso além da fala e do caderno"
              }.`}
        </p>
        <div className="mt-5 space-y-6">
          {Array.from(groups.entries()).map(([key, items]) => (
            <div key={key} className="border-t-2 border-ink pt-3">
              <h4 className="text-lg">
                {key === "none" ? "Sem recurso extra" : RESOURCE_LABELS[key]}
              </h4>
              <ul className="mt-2 divide-y divide-line">
                {items.map((item) => (
                  <li key={`${key}-${item.id}`} className="grid gap-x-6 gap-y-1 py-3 sm:grid-cols-[7rem_1fr]">
                    <span className="text-sm font-bold tabular-nums">
                      Página {item.page_index}
                      <span className="block font-normal text-ink-soft">
                        {PRIORITY_LABELS[item.priority]}
                      </span>
                    </span>
                    <div>
                      <p className="font-bold">{item.action_title}</p>
                      <p>{item.concrete_instruction}</p>
                      <p className="mt-1 text-sm text-ink-soft">
                        Para{" "}
                        {joinList(
                          item.target_pseudonyms.map((target) =>
                            /^turma$/i.test(target) ? "a turma toda" : studentName(target),
                          ),
                        ) || "a turma toda"}
                        {item.estimated_extra_prep_minutes
                          ? `, ${item.estimated_extra_prep_minutes} min de preparo`
                          : ""}
                        .
                        {item.uses_only_allowed_resources ? null : (
                          <strong className="ml-1 text-mark-deep">
                            Atenção: pede um recurso que a sala não tem.
                          </strong>
                        )}
                      </p>
                      {item.fallback_if_unavailable ? (
                        <p className="mt-1 text-sm">
                          <strong>Se faltar no dia: </strong>
                          {item.fallback_if_unavailable}
                        </p>
                      ) : null}
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </section>

      {plan.hard_constraints_applied.length ? (
        <section aria-labelledby="limites-titulo">
          <h3 id="limites-titulo" className="font-display text-xl font-bold">
            Limites da sala que o plano respeitou
          </h3>
          <ul className="mt-2 grid gap-x-8 gap-y-1 sm:grid-cols-2">
            {plan.hard_constraints_applied.map((rule) => (
              <li key={rule} className="border-l-[3px] border-board pl-3">
                {RULE_LABELS[rule] ?? rule}
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      <section aria-labelledby="pei-titulo">
        <h3 id="pei-titulo" className="font-display text-xl font-bold">
          PEI de cada aluno
        </h3>
        <div className="mt-4">
          <LivePeiDrawer
            plan={plan}
            students={simulation.students}
            feedback={simulation.parallel_feedback}
          />
        </div>
      </section>
    </div>
  );
}
