"use client";

import type { SimulationRecord } from "../../lib/api";
import {
  BARRIER_LABELS,
  PRIORITY_LABELS,
  RESOURCE_LABELS,
  joinList,
  studentName,
} from "../../lib/labels";
import { slotsFor } from "../../lib/plan";
import type { JudgeSynthesisOutput } from "../../types/domain";
import { AnnotatedPage, type PageQuote } from "../plan/AnnotatedPage";
import { TimeRuler } from "../plan/TimeRuler";
import { RejectedIdeasBox } from "./RejectedIdeasBox";

/** Aba "Onde trava": a régua da aula e cada página anotada com o que fazer. */
export function SlideComparisonView({
  plan,
  simulation,
}: {
  plan: JudgeSynthesisOutput;
  simulation: SimulationRecord;
}) {
  const feedback = simulation.parallel_feedback;
  const quotesByPage = new Map<number, PageQuote[]>();
  for (const student of feedback?.students ?? []) {
    for (const point of student.friction_points) {
      if (!point.internal_monologue_quote) continue;
      const list = quotesByPage.get(point.page_index) ?? [];
      list.push({
        who: studentName(student.pseudonym),
        text: point.internal_monologue_quote,
        barrier: BARRIER_LABELS[point.barrier_category] ?? undefined,
        evidence: point.linked_exam_evidence?.question_id ?? null,
      });
      quotesByPage.set(point.page_index, list);
    }
  }

  const notesByPage = new Map<number, string[]>();
  for (const note of feedback?.class?.collective_bottlenecks ?? []) {
    const match = note.match(/^Página\s+(\d+):\s*(.+)$/i);
    if (!match) continue;
    const list = notesByPage.get(Number(match[1])) ?? [];
    list.push(match[2]);
    notesByPage.set(Number(match[1]), list);
  }

  const pages = [...plan.page_by_page_plan].sort(
    (a, b) => a.page_index - b.page_index,
  );

  if (!pages.length) {
    return (
      <p className="surface">
        O teste não encontrou nenhum ponto de travamento por página. O roteiro
        completo está na aba “Roteiro da aula”.
      </p>
    );
  }

  const titles = new Map(
    simulation.lesson.pages.map((page) => [page.page_index, page.title_guess]),
  );
  const slots = slotsFor(plan, simulation.classroom.duration_minutes);
  const slotByPage = new Map(slots.map((slot) => [slot.page, slot]));

  return (
    <div className="space-y-10">
      <div className="sticky top-0 z-10 -mx-4 border-b border-line bg-paper px-4 pb-2 pt-3 sm:-mx-6 sm:px-6 print:static print:border-0">
        <TimeRuler
          label="Linha do tempo da aula"
          slots={slots.map((slot) => ({
            ...slot,
            stuck:
              pages.find((page) => page.page_index === slot.page)?.blocked_students
                .length ?? 0,
            title: titles.get(slot.page) ?? undefined,
          }))}
          hrefFor={(page) => `#pagina-${page}`}
        />
        <p className="mt-1 text-sm text-ink-soft print:hidden">
          Cada faixa é uma página, na largura do tempo que ela ocupa. Cada risco
          vermelho é um aluno que trava ali. Toque numa página para ir até ela.
        </p>
      </div>

      {pages.map((page) => {
        const slot = slotByPage.get(page.page_index);
        const stuck = page.blocked_students.map(studentName).sort();
        const title = titles.get(page.page_index) ?? "";
        // O trecho começa pelo título da página, que já está no cabeçalho.
        const excerpt =
          title && page.original_excerpt.startsWith(title)
            ? page.original_excerpt.slice(title.length).trimStart()
            : page.original_excerpt;
        return (
          <AnnotatedPage
            key={page.page_index}
            id={`pagina-${page.page_index}`}
            page={page.page_index}
            title={title || undefined}
            time={slot ? `dos ${slot.start} aos ${slot.end} min` : undefined}
            risk={page.risk_level}
            stuck={
              stuck.length
                ? `${stuck.length === 1 ? "Trava" : "Travam"}: ${joinList(stuck)}.`
                : "Nenhum aluno acompanhado trava aqui."
            }
            excerpt={excerpt}
            quotes={(quotesByPage.get(page.page_index) ?? []).sort((a, b) =>
              a.who.localeCompare(b.who),
            )}
            classNotes={notesByPage.get(page.page_index)}
            lead={page.adapted_plan_for_page}
            actions={page.micro_adaptations.map((adaptation) => ({
              id: adaptation.id,
              title: adaptation.action_title,
              priority: PRIORITY_LABELS[adaptation.priority],
              instruction: adaptation.concrete_instruction,
              targets:
                joinList(adaptation.target_pseudonyms.map(studentName)) ||
                "Turma toda",
              uses: adaptation.required_resources.length
                ? joinList(
                    adaptation.required_resources.map((resource) =>
                      (RESOURCE_LABELS[resource] ?? resource).toLowerCase(),
                    ),
                  )
                : "nenhum recurso extra",
              allowed: adaptation.uses_only_allowed_resources,
              success:
                adaptation.success_criterion ||
                "Sem critério definido. Combine um antes da aula.",
              fallback: adaptation.fallback_if_unavailable || undefined,
              prepMinutes: adaptation.estimated_extra_prep_minutes || undefined,
            }))}
            assumptions={page.assumptions}
          />
        );
      })}

      <RejectedIdeasBox ideas={plan.rejected_utopian_ideas} />
    </div>
  );
}
