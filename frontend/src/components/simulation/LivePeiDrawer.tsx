"use client";

import { FileDown, Printer } from "lucide-react";

import { downloadText, type SimulationRecord } from "../../lib/api";
import { BARRIER_LABELS, DIFFICULTY_LABELS, studentName } from "../../lib/labels";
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
    `# PEI de ${studentName(pseudonym)}`,
    "",
    student ? `Perfil: ${student.cognitive_profile}` : "Perfil não disponível.",
    "",
    "## Lacunas comprovadas",
    ...(student?.gap_map.error_patterns.length
      ? student.gap_map.error_patterns.map(
          (pattern) =>
            `- ${pattern.topic} (dificuldade ${DIFFICULTY_LABELS[pattern.severity] ?? pattern.severity}), visto em: ${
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
      <p className="surface">
        Nenhum aluno acompanhado precisou de adaptação individual neste teste. O
        plano da turma está na aba “Roteiro da aula”.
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
      `pei-${studentName(detail.pseudonym).replace(/\s+/g, "-").toLowerCase()}.md`,
      text,
      "text/markdown;charset=utf-8",
    );
    push("PEI baixado.", "success");
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <p className="max-w-2xl text-base">
          O que este teste mostrou sobre cada aluno acompanhado. Serve para você
          revisar e levar ao PEI; não é diagnóstico.
        </p>
        <Button
          size="sm"
          variant="secondary"
          className="print:hidden"
          onClick={() => window.print()}
          icon={<Printer aria-hidden="true" className="h-4 w-4" />}
        >
          Imprimir os PEIs
        </Button>
      </div>

      {details.map((detail, index) => (
        <section
          key={detail.pseudonym}
          className="space-y-4 border-t-2 border-ink pt-3"
          aria-label={`PEI de ${studentName(detail.pseudonym)}`}
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="font-display text-xl font-bold">
                {studentName(detail.pseudonym)}
              </h3>
              <p className="muted">
                {detail.student?.cognitive_profile ?? "Perfil não informado"}
              </p>
            </div>
            <Button
              size="sm"
              variant="secondary"
              className="print:hidden"
              onClick={() => exportOne(index)}
              icon={<FileDown aria-hidden="true" className="h-4 w-4" />}
            >
              Baixar PEI
            </Button>
          </div>

          <div>
            <h5 className="flex items-center gap-1.5 text-sm font-bold text-ink">
              Lacunas vistas na prova
            </h5>
            {detail.student?.gap_map.error_patterns.length ? (
              <ul className="mt-1 space-y-1 text-sm ">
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
                      Dificuldade {DIFFICULTY_LABELS[pattern.severity]}
                    </Badge>{" "}
                    {pattern.topic}
                    {pattern.evidence.find((item) => item.question_id) ? (
                      <span className="muted">
                        {" "}
                        (
                        {
                          pattern.evidence.find((item) => item.question_id)
                            ?.question_id
                        }
                        )
                      </span>
                    ) : null}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="muted mt-1">Nenhuma lacuna vista na prova.</p>
            )}
          </div>

          <div>
            <h5 className="flex items-center gap-1.5 text-sm font-bold text-ink">
              Onde travou nesta aula
            </h5>
            {detail.friction.length ? (
              <ul className="mt-1 space-y-1 text-sm text-ink-soft">
                {detail.friction.map((item) => (
                  <li key={`${item.page}-${item.quote}`}>
                    Página {item.page}: “{item.quote}” ({item.barrier})
                  </li>
                ))}
              </ul>
            ) : (
              <p className="muted mt-1">Não travou em nenhuma página.</p>
            )}
          </div>

          <div>
            <h5 className="text-sm font-bold text-ink">
              Adaptações combinadas
            </h5>
            {detail.adaptations.length ? (
              <ul className="mt-1 space-y-1 text-sm text-ink-soft">
                {detail.adaptations.map((item) => (
                  <li key={`${item.title}-${item.criterion}`}>
                    <strong>{item.title}:</strong> {item.criterion}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="muted mt-1">Nenhuma adaptação individual.</p>
            )}
          </div>

          {detail.updates.length ? (
            <div className="rounded-card border border-board-line bg-board-tint/70 p-4 text-sm">
              <h5 className="font-bold text-board">Para registrar no PEI</h5>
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
