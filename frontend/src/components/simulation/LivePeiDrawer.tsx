"use client";

import {
  FileDown,
  Gauge,
  Printer,
  TriangleAlert,
} from "lucide-react";

import { downloadText, type SimulationRecord } from "../../lib/api";
import { BARRIER_LABELS, RISK_LABELS } from "../../lib/labels";
import type { JudgeSynthesisOutput, StudentProfile } from "../../types/domain";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";
import { useToast } from "../ui/Toast";

function peiText(
  pseudonym: string,
  student: StudentProfile | undefined,
  updates: string[],
  friction: Array<{ page: number; quote: string; barrier: string }>,
  adaptations: Array<{ title: string; criterion: string }>,
) {
  const lines = [
    `# PEI vivo — ${pseudonym}`,
    "",
    student ? `Perfil: ${student.cognitive_profile}` : "Perfil não disponível.",
    "",
    "## Lacunas comprovadas",
    ...(student?.gap_map.error_patterns.length
      ? student.gap_map.error_patterns.map(
          (pattern) =>
            `- ${pattern.topic} (${RISK_LABELS[pattern.severity] ?? pattern.severity}) — evidência ${
              pattern.evidence.find((item) => item.question_id)?.question_id ?? "observação"
            }`,
        )
      : ["- Sem lacuna comprovada na prova."]),
    "",
    "## Pontos de travamento nesta aula",
    ...(friction.length
      ? friction.map((item) => `- Página ${item.page}: “${item.quote}” (${item.barrier})`)
      : ["- Sem travamento registrado nesta aula."]),
    "",
    "## Adaptações registradas",
    ...(adaptations.length
      ? adaptations.map((item) => `- ${item.title}: ${item.criterion}`)
      : ["- Nenhuma adaptação individual registrada."]),
    "",
    "## Atualizações do PEI",
    ...(updates.length ? updates.map((item) => `- ${item}`) : ["- Sem atualização."]),
    "",
    "> Sugestões pedagógicas geradas por IA. A decisão final é do professor.",
  ];
  return lines.join("\n");
}

export function LivePeiDrawer({
  plan,
  students,
  feedback,
}: {
  plan: JudgeSynthesisOutput;
  students: StudentProfile[];
  feedback: SimulationRecord["parallel_feedback"];
}) {
  const { push } = useToast();
  const pseudonyms = Array.from(
    new Set([
      ...Object.keys(plan.living_pei_updates),
      ...plan.page_by_page_plan.flatMap((page) => page.blocked_students),
    ]),
  );

  const details = pseudonyms.map((pseudonym) => {
    const student = students.find((item) => item.pseudonym === pseudonym);
    const feedbackStudent = feedback?.students.find(
      (item) => item.pseudonym === pseudonym,
    );
    const friction = (feedbackStudent?.friction_points ?? []).map((point) => ({
      page: point.page_index,
      quote: point.internal_monologue_quote,
      barrier: BARRIER_LABELS[point.barrier_category] ?? point.barrier_category,
    }));
    const adaptations = plan.page_by_page_plan.flatMap((page) =>
      page.micro_adaptations
        .filter((adaptation) =>
          adaptation.target_pseudonyms.includes(pseudonym),
        )
        .map((adaptation) => ({
          title: adaptation.action_title,
          criterion: adaptation.success_criterion,
        })),
    );
    const updates = plan.living_pei_updates[pseudonym] ?? [];
    return { pseudonym, student, friction, adaptations, updates };
  });

  if (!details.length) {
    return (
      <p className="surface muted">
        Nenhum PEI individual foi acionado nesta simulação. O plano da turma está
        na aba “Plano consolidado”.
      </p>
    );
  }

  const exportOne = (index: number) => {
    const detail = details[index];
    const text = peiText(
      detail.pseudonym,
      detail.student,
      detail.updates,
      detail.friction,
      detail.adaptations,
    );
    downloadText(
      `pei-${detail.pseudonym.replace(/[^\w]+/g, "")}.md`,
      text,
      "text/markdown;charset=utf-8",
    );
    push("PEI exportado.", "success");
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-base">PEI vivo</h3>
          <p className="muted mt-1">
            O que a aula simulada revelou sobre cada estudante — para revisão do
            professor, não para diagnóstico.
          </p>
        </div>
        <Button
          size="sm"
          variant="secondary"
          onClick={() => window.print()}
          icon={<Printer aria-hidden="true" className="h-4 w-4" />}
        >
          Imprimir
        </Button>
      </div>

      {details.map((detail, index) => (
        <section
          key={detail.pseudonym}
          className="space-y-3 rounded-card border border-slate-200 bg-white p-4"
          aria-label={`PEI de ${detail.pseudonym}`}
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h4 className="text-base">{detail.pseudonym}</h4>
              <p className="muted">
                {detail.student?.cognitive_profile ?? "Perfil compartilhado"}
              </p>
            </div>
            <Button
              size="sm"
              variant="ghost"
              onClick={() => exportOne(index)}
              icon={<FileDown aria-hidden="true" className="h-4 w-4" />}
            >
              Exportar PEI
            </Button>
          </div>

          <div>
            <h5 className="flex items-center gap-1.5 text-sm font-semibold text-slate-900">
              <Gauge aria-hidden="true" className="h-4 w-4 text-indigo-700" />
              Lacunas comprovadas
            </h5>
            {detail.student?.gap_map.error_patterns.length ? (
              <ul className="mt-1 space-y-1 text-sm text-slate-700">
                {detail.student.gap_map.error_patterns.map((pattern) => (
                  <li key={pattern.topic}>
                    <Badge
                      tone={
                        pattern.severity === "HIGH"
                          ? "danger"
                          : pattern.severity === "MEDIUM"
                            ? "warning"
                            : "success"
                      }
                    >
                      {RISK_LABELS[pattern.severity]}
                    </Badge>{" "}
                    {pattern.topic}
                    {pattern.evidence.find((item) => item.question_id) ? (
                      <span className="muted">
                        {" "}
                        ·{" "}
                        {
                          pattern.evidence.find((item) => item.question_id)
                            ?.question_id
                        }
                      </span>
                    ) : null}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="muted mt-1">Sem lacuna comprovada na prova.</p>
            )}
          </div>

          <div>
            <h5 className="flex items-center gap-1.5 text-sm font-semibold text-slate-900">
              <TriangleAlert aria-hidden="true" className="h-4 w-4 text-amber-700" />
              Travamentos nesta aula
            </h5>
            {detail.friction.length ? (
              <ul className="mt-1 space-y-1 text-sm text-slate-700">
                {detail.friction.map((item) => (
                  <li key={`${item.page}-${item.quote}`}>
                    Página {item.page}: “{item.quote}” ({item.barrier})
                  </li>
                ))}
              </ul>
            ) : (
              <p className="muted mt-1">Sem travamento registrado nesta aula.</p>
            )}
          </div>

          <div>
            <h5 className="text-sm font-semibold text-slate-900">
              Adaptações registradas
            </h5>
            {detail.adaptations.length ? (
              <ul className="mt-1 space-y-1 text-sm text-slate-700">
                {detail.adaptations.map((item) => (
                  <li key={`${item.title}-${item.criterion}`}>
                    <strong>{item.title}:</strong> {item.criterion}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="muted mt-1">Nenhuma adaptação individual registrada.</p>
            )}
          </div>

          {detail.updates.length ? (
            <div className="rounded-card bg-slate-50 p-2 text-sm text-slate-700">
              <h5 className="font-semibold">Atualizações do PEI</h5>
              <ul className="mt-1 list-disc space-y-1 pl-5">
                {detail.updates.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
          ) : null}
        </section>
      ))}
    </div>
  );
}
