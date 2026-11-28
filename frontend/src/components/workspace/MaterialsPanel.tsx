"use client";

import { Check, FileText, Plus, Printer } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import {
  ApiRequestError,
  approveSheet,
  createActivity,
  createSheet,
  fetchMaterials,
  getStudentCopy,
  type ActivityInput,
  type MaterialsResponse,
  type SheetInput,
  type SimulationRecord,
} from "../../lib/api";
import {
  MATERIAL_KIND_LABELS,
  MATERIAL_ROLE_LABELS,
  SHEET_KIND_LABELS,
  SHEET_STATUS_LABELS,
  studentName,
  studentNames,
} from "../../lib/labels";
import type {
  Activity,
  MicroAdaptation,
  SheetVersion,
  StudentProfile,
  StudentSheetCopy,
} from "../../types/domain";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";
import { Modal } from "../ui/Modal";
import { useToast } from "../ui/Toast";

function messageOf(error: unknown): string {
  if (error instanceof ApiRequestError) return error.message;
  return "Não foi possível concluir. Tente de novo.";
}

function splitLines(value: string): string[] {
  return value
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean);
}

function asStrings(value: unknown): string[] {
  if (!Array.isArray(value)) return [];
  return value.filter((item): item is string => typeof item === "string");
}

/** Enunciado, instruções e apoios de uma folha, sem a visão docente. */
function SheetBody({ content }: { content: Record<string, unknown> }) {
  const statement = typeof content.statement === "string" ? content.statement : "";
  const instructions = asStrings(content.instructions);
  const supports = asStrings(content.supports);
  const blocks = asStrings(
    Array.isArray(content.blocks)
      ? content.blocks.map((block) =>
          block && typeof block === "object"
            ? (block as { text?: unknown }).text
            : block,
        )
      : [],
  );
  const extra = Object.entries(content).filter(
    ([key]) => !["statement", "instructions", "supports", "blocks"].includes(key),
  );

  return (
    <div className="space-y-3">
      {statement ? <p className="text-base">{statement}</p> : null}
      {blocks.length ? (
        <div className="space-y-2">
          {blocks.map((text, index) => (
            <p key={index}>{text}</p>
          ))}
        </div>
      ) : null}
      {instructions.length ? (
        <div>
          <h5 className="text-sm font-bold text-ink">Instruções</h5>
          <ol className="mt-1 list-decimal space-y-1 pl-5 text-ink-soft">
            {instructions.map((item, index) => (
              <li key={index}>{item}</li>
            ))}
          </ol>
        </div>
      ) : null}
      {supports.length ? (
        <div>
          <h5 className="text-sm font-bold text-ink">Apoios na folha</h5>
          <ul className="mt-1 list-disc space-y-1 pl-5 text-ink-soft">
            {supports.map((item, index) => (
              <li key={index}>{item}</li>
            ))}
          </ul>
        </div>
      ) : null}
      {extra.length ? (
        <pre className="overflow-auto whitespace-pre-wrap rounded-card border border-line bg-paper p-3 font-sans text-xs text-ink-soft">
          {JSON.stringify(Object.fromEntries(extra), null, 2)}
        </pre>
      ) : null}
    </div>
  );
}

function recipientsOf(sheet: SheetVersion): string {
  if (sheet.kind === "BASE") return "Turma toda";
  if (sheet.recipient_pseudonyms.length) {
    return studentNames(sheet.recipient_pseudonyms);
  }
  return "Turma toda";
}

function SheetCard({
  sheet,
  approving,
  onApprove,
  onPrintCopy,
}: {
  sheet: SheetVersion;
  approving: boolean;
  onApprove: (sheet: SheetVersion) => void;
  onPrintCopy: (sheet: SheetVersion) => void;
}) {
  const teacher = sheet.teacher_view;
  return (
    <article className="surface space-y-4">
      <header className="flex flex-wrap items-start justify-between gap-3">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone={sheet.kind === "ADAPTED" ? "info" : "neutral"}>
              {SHEET_KIND_LABELS[sheet.kind] ?? sheet.kind}
            </Badge>
            <Badge tone={sheet.status === "APPROVED" ? "success" : "warning"}>
              {SHEET_STATUS_LABELS[sheet.status] ?? sheet.status}
            </Badge>
          </div>
          <h4 className="mt-2 text-lg">{sheet.title}</h4>
          <p className="muted">Para {recipientsOf(sheet)}</p>
        </div>
        <div className="flex shrink-0 gap-2 print:hidden">
          {sheet.status === "DRAFT" ? (
            <Button
              size="sm"
              onClick={() => onApprove(sheet)}
              isLoading={approving}
              icon={<Check aria-hidden="true" className="h-4 w-4" />}
            >
              Aprovar
            </Button>
          ) : (
            <Button
              size="sm"
              variant="secondary"
              onClick={() => onPrintCopy(sheet)}
              icon={<Printer aria-hidden="true" className="h-4 w-4" />}
            >
              Cópia do aluno
            </Button>
          )}
        </div>
      </header>

      <SheetBody content={sheet.content} />

      {sheet.applied_supports.length ? (
        <div>
          <h5 className="text-sm font-bold text-ink">Apoios combinados</h5>
          <ul className="mt-1 list-disc space-y-1 pl-5 text-sm text-ink-soft">
            {sheet.applied_supports.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      ) : null}

      {teacher.evidence.length || teacher.observations || teacher.rationale ? (
        <div className="rounded-card border border-board-line bg-board-tint/70 p-4 text-sm">
          <h5 className="font-bold text-board">Para o professor</h5>
          {teacher.evidence.length ? (
            <ul className="mt-1 space-y-1">
              {teacher.evidence.map((ref, index) => (
                <li key={index}>
                  {ref.question_id ? `Questão ${ref.question_id}` : "Observação"}
                  {ref.excerpt ? `: “${ref.excerpt}”` : ""}
                </li>
              ))}
            </ul>
          ) : null}
          {teacher.observations ? (
            <p className="mt-1">
              <strong>Evidência:</strong> {teacher.observations}
            </p>
          ) : null}
          {teacher.rationale ? (
            <p className="mt-1">
              <strong>Justificativa:</strong> {teacher.rationale}
            </p>
          ) : null}
        </div>
      ) : null}
    </article>
  );
}

function ActivityForm({
  simulation,
  submitting,
  onSubmit,
  onClose,
}: {
  simulation: SimulationRecord;
  submitting: boolean;
  onSubmit: (input: ActivityInput) => void;
  onClose: () => void;
}) {
  const [title, setTitle] = useState("");
  const [pageIndex, setPageIndex] = useState<number | "">("");
  const [grouping, setGrouping] = useState("");
  const [description, setDescription] = useState("");
  const [adaptationIds, setAdaptationIds] = useState<string[]>([]);

  const pages = simulation.lesson.pages;
  const adaptations: Array<MicroAdaptation & { page: number }> =
    simulation.judge_output?.page_by_page_plan.flatMap((page) =>
      page.micro_adaptations.map((item) => ({ ...item, page: page.page_index })),
    ) ?? [];
  const pageAdaptations =
    pageIndex === "" ? [] : adaptations.filter((item) => item.page === pageIndex);

  const toggle = (id: string) => {
    setAdaptationIds((current) =>
      current.includes(id) ? current.filter((item) => item !== id) : [...current, id],
    );
  };

  return (
    <Modal
      open
      title="Nova atividade"
      description="Uma atividade é um momento da aula que rende uma folha para entregar."
      onClose={onClose}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Cancelar
          </Button>
          <Button
            disabled={!title.trim()}
            isLoading={submitting}
            onClick={() =>
              onSubmit({
                title: title.trim(),
                page_index: pageIndex === "" ? null : pageIndex,
                grouping: grouping.trim() || null,
                description: description.trim() || null,
                adaptation_ids: adaptationIds,
              })
            }
          >
            Criar atividade
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <div>
          <label className="field-label" htmlFor="atividade-titulo">
            Título
          </label>
          <input
            id="atividade-titulo"
            className="field"
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            placeholder="Resolução individual"
          />
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="field-label" htmlFor="atividade-pagina">
              Página do material
            </label>
            <select
              id="atividade-pagina"
              className="field"
              value={pageIndex}
              onChange={(event) =>
                setPageIndex(event.target.value === "" ? "" : Number(event.target.value))
              }
            >
              <option value="">Sem página</option>
              {pages.map((page) => (
                <option key={page.page_index} value={page.page_index}>
                  Página {page.page_index}
                  {page.title_guess ? ` — ${page.title_guess}` : ""}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="field-label" htmlFor="atividade-agrupamento">
              Como os alunos trabalham
            </label>
            <select
              id="atividade-agrupamento"
              className="field"
              value={grouping}
              onChange={(event) => setGrouping(event.target.value)}
            >
              <option value="">Não informado</option>
              <option value="individual">Individual</option>
              <option value="dupla">Em dupla</option>
              <option value="grupo">Em grupo</option>
              <option value="turma">Turma toda</option>
            </select>
          </div>
        </div>
        <div>
          <label className="field-label" htmlFor="atividade-descricao">
            Descrição
          </label>
          <textarea
            id="atividade-descricao"
            className="field min-h-24"
            value={description}
            onChange={(event) => setDescription(event.target.value)}
          />
        </div>
        {pageAdaptations.length ? (
          <fieldset>
            <legend className="field-label">
              Adaptações do plano ligadas a esta página
            </legend>
            <ul className="mt-2 space-y-2">
              {pageAdaptations.map((item) => (
                <li key={item.id} className="flex items-start gap-3">
                  <input
                    id={`adaptacao-${item.id}`}
                    type="checkbox"
                    className="mt-0.5 h-5 w-5 shrink-0"
                    checked={adaptationIds.includes(item.id)}
                    onChange={() => toggle(item.id)}
                  />
                  <label htmlFor={`adaptacao-${item.id}`} className="text-sm">
                    <strong>{item.action_title}</strong>
                    {" — "}
                    {item.concrete_instruction}
                  </label>
                </li>
              ))}
            </ul>
          </fieldset>
        ) : null}
      </div>
    </Modal>
  );
}

function SheetForm({
  activity,
  students,
  lessonId,
  baseSheet,
  submitting,
  onSubmit,
  onClose,
}: {
  activity: Activity;
  students: StudentProfile[];
  lessonId: string;
  baseSheet: SheetVersion | null;
  submitting: boolean;
  onSubmit: (input: SheetInput) => void;
  onClose: () => void;
}) {
  const [kind, setKind] = useState<"BASE" | "ADAPTED">(baseSheet ? "ADAPTED" : "BASE");
  const [title, setTitle] = useState("");
  const [statement, setStatement] = useState("");
  const [instructions, setInstructions] = useState("");
  const [supports, setSupports] = useState("");
  const [applied, setApplied] = useState("");
  const [recipients, setRecipients] = useState<string[]>([]);
  const [rationale, setRationale] = useState("");
  const [observations, setObservations] = useState("");

  const hasContent = Boolean(statement.trim() || instructions.trim() || supports.trim());
  const canSubmit =
    Boolean(title.trim()) && hasContent && (kind === "BASE" || recipients.length > 0);

  const toggleRecipient = (id: string) => {
    setRecipients((current) =>
      current.includes(id) ? current.filter((item) => item !== id) : [...current, id],
    );
  };

  const submit = () => {
    const content: Record<string, unknown> = {};
    if (statement.trim()) content.statement = statement.trim();
    if (instructions.trim()) content.instructions = splitLines(instructions);
    if (supports.trim()) content.supports = splitLines(supports);
    onSubmit({
      kind,
      title: title.trim(),
      content,
      recipients: kind === "ADAPTED" ? recipients : [],
      base_sheet_id: kind === "ADAPTED" ? (baseSheet?.id ?? null) : null,
      origin:
        kind === "BASE" && activity.page_index
          ? {
              material_id: lessonId,
              page_index: activity.page_index,
              question_id: null,
              excerpt: null,
            }
          : null,
      applied_supports: splitLines(applied),
      teacher_view: {
        evidence: [],
        observations: observations.trim() || null,
        rationale: rationale.trim() || null,
      },
    });
  };

  return (
    <Modal
      open
      title={`Folha de “${activity.title}”`}
      description="A folha-base vai para a turma toda; a personalizada, para alunos escolhidos."
      onClose={onClose}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Cancelar
          </Button>
          <Button disabled={!canSubmit} isLoading={submitting} onClick={submit}>
            Criar folha
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <fieldset>
          <legend className="field-label">Tipo de folha</legend>
          <div className="mt-2 flex flex-wrap gap-3">
            <label className="flex items-center gap-2 text-sm">
              <input
                type="radio"
                name="tipo-folha"
                className="h-5 w-5"
                checked={kind === "BASE"}
                onChange={() => {
                  setKind("BASE");
                  setRecipients([]);
                }}
              />
              Folha-base (turma toda)
            </label>
            <label className="flex items-center gap-2 text-sm">
              <input
                type="radio"
                name="tipo-folha"
                className="h-5 w-5"
                checked={kind === "ADAPTED"}
                disabled={!baseSheet}
                onChange={() => setKind("ADAPTED")}
              />
              Versão personalizada
            </label>
          </div>
          {kind === "ADAPTED" && !baseSheet ? (
            <p className="mt-2 text-sm text-mark-deep">
              Crie a folha-base antes da versão personalizada.
            </p>
          ) : null}
        </fieldset>

        <div>
          <label className="field-label" htmlFor="folha-titulo">
            Título
          </label>
          <input
            id="folha-titulo"
            className="field"
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            placeholder="Folha da turma"
          />
        </div>

        <div>
          <label className="field-label" htmlFor="folha-enunciado">
            Enunciado
          </label>
          <textarea
            id="folha-enunciado"
            className="field min-h-20"
            value={statement}
            onChange={(event) => setStatement(event.target.value)}
          />
        </div>

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="field-label" htmlFor="folha-instrucoes">
              Instruções (uma por linha)
            </label>
            <textarea
              id="folha-instrucoes"
              className="field min-h-20"
              value={instructions}
              onChange={(event) => setInstructions(event.target.value)}
            />
          </div>
          <div>
            <label className="field-label" htmlFor="folha-apoios">
              Apoios impressos na folha (um por linha)
            </label>
            <textarea
              id="folha-apoios"
              className="field min-h-20"
              value={supports}
              onChange={(event) => setSupports(event.target.value)}
            />
          </div>
        </div>

        <div>
          <label className="field-label" htmlFor="folha-apoios-combinados">
            Apoios combinados com o aluno (um por linha)
          </label>
          <textarea
            id="folha-apoios-combinados"
            className="field min-h-16"
            value={applied}
            onChange={(event) => setApplied(event.target.value)}
          />
        </div>

        {kind === "ADAPTED" ? (
          <fieldset>
            <legend className="field-label">Quem recebe esta versão</legend>
            <ul className="mt-2 grid gap-2 sm:grid-cols-2">
              {students.map((student) => (
                <li key={student.id} className="flex items-center gap-3">
                  <input
                    id={`destinatario-${student.id}`}
                    type="checkbox"
                    className="h-5 w-5"
                    checked={recipients.includes(student.id)}
                    onChange={() => toggleRecipient(student.id)}
                  />
                  <label htmlFor={`destinatario-${student.id}`} className="text-sm">
                    {studentName(student.pseudonym)}
                  </label>
                </li>
              ))}
            </ul>
          </fieldset>
        ) : null}

        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="field-label" htmlFor="folha-evidencia">
              Evidência que sustenta a folha
            </label>
            <textarea
              id="folha-evidencia"
              className="field min-h-16"
              value={observations}
              onChange={(event) => setObservations(event.target.value)}
            />
          </div>
          <div>
            <label className="field-label" htmlFor="folha-justificativa">
              Justificativa da personalização
            </label>
            <textarea
              id="folha-justificativa"
              className="field min-h-16"
              value={rationale}
              onChange={(event) => setRationale(event.target.value)}
            />
          </div>
        </div>
      </div>
    </Modal>
  );
}

/** Bloco "Materiais" (Spec 10): atividades, folha-base e versões personalizadas. */
export function MaterialsPanel({ simulation }: { simulation: SimulationRecord }) {
  const { push } = useToast();
  const [data, setData] = useState<MaterialsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activityOpen, setActivityOpen] = useState(false);
  const [sheetFor, setSheetFor] = useState<Activity | null>(null);
  const [copy, setCopy] = useState<StudentSheetCopy | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  const reload = useCallback(async () => {
    try {
      setData(await fetchMaterials(simulation.id));
      setError(null);
    } catch (cause) {
      setError(messageOf(cause));
    } finally {
      setLoading(false);
    }
  }, [simulation.id]);

  useEffect(() => {
    void reload();
  }, [reload]);

  const students = simulation.students;
  const lessonId = simulation.lesson.id;

  const handleCreateActivity = async (input: ActivityInput) => {
    setBusy("activity");
    try {
      await createActivity(simulation.id, input);
      push("Atividade criada.", "success");
      setActivityOpen(false);
      await reload();
    } catch (cause) {
      push(messageOf(cause), "danger");
    } finally {
      setBusy(null);
    }
  };

  const handleCreateSheet = async (activity: Activity, input: SheetInput) => {
    setBusy(`sheet:${activity.id}`);
    try {
      await createSheet(activity.id, input);
      push("Folha criada.", "success");
      setSheetFor(null);
      await reload();
    } catch (cause) {
      push(messageOf(cause), "danger");
    } finally {
      setBusy(null);
    }
  };

  const handleApprove = async (sheet: SheetVersion) => {
    setBusy(sheet.id);
    try {
      await approveSheet(sheet.id);
      push("Folha aprovada. A cópia do aluno já pode ser impressa.", "success");
      await reload();
    } catch (cause) {
      push(messageOf(cause), "danger");
    } finally {
      setBusy(null);
    }
  };

  const handlePrintCopy = async (sheet: SheetVersion) => {
    try {
      setCopy(await getStudentCopy(sheet.id));
    } catch (cause) {
      push(messageOf(cause), "danger");
    }
  };

  if (loading) {
    return <p className="text-ink-soft" aria-live="polite">Abrindo os materiais…</p>;
  }

  if (error || !data) {
    return (
      <div role="alert" className="notice notice-error max-w-2xl space-y-3">
        <p className="font-bold">Não foi possível abrir os materiais.</p>
        <p>{error}</p>
        <Button size="sm" variant="secondary" onClick={() => void reload()}>
          Tentar de novo
        </Button>
      </div>
    );
  }

  const activityWith = (id: string) =>
    data.activities.find((entry) => entry.activity.id === id)?.sheets ?? [];

  return (
    <div className="space-y-10">
      <section aria-labelledby="usados-titulo">
        <h3 id="usados-titulo" className="font-display text-xl font-bold">
          O que esta aula usou
        </h3>
        <ul className="mt-2 flex flex-wrap gap-2">
          {data.used.map((material) => (
            <li key={`${material.material_id}-${material.role}`}>
              <Badge tone="neutral">
                {MATERIAL_KIND_LABELS[material.kind] ?? material.kind} ·{" "}
                {MATERIAL_ROLE_LABELS[material.role] ?? material.role}:{" "}
                {material.title ?? material.material_id}
              </Badge>
            </li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="atividades-titulo">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 id="atividades-titulo" className="font-display text-xl font-bold">
              Atividades e folhas
            </h3>
            <p className="mt-1 max-w-3xl text-ink-soft">
              Compare a folha-base com a versão personalizada, confira o apoio e a
              evidência, aprove e imprima a cópia do aluno.
            </p>
          </div>
          <Button
            size="sm"
            variant="secondary"
            onClick={() => setActivityOpen(true)}
            icon={<Plus aria-hidden="true" className="h-4 w-4" />}
          >
            Nova atividade
          </Button>
        </div>

        {data.activities.length === 0 ? (
          <p className="surface mt-4">
            Nenhuma atividade ainda. Crie uma atividade e a folha-base para começar.
          </p>
        ) : (
          <div className="mt-6 space-y-10">
            {data.activities.map(({ activity, sheets }) => {
              const base = sheets.filter((sheet) => sheet.kind === "BASE");
              const adapted = sheets.filter((sheet) => sheet.kind === "ADAPTED");
              const baseSheet = base[0] ?? null;
              return (
                <section key={activity.id} className="border-t-2 border-ink pt-5">
                  <header className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <h4 className="text-lg">{activity.title}</h4>
                      <p className="muted">
                        {activity.page_index
                          ? `Página ${activity.page_index}`
                          : "Sem página definida"}
                        {activity.grouping ? ` · ${activity.grouping}` : ""}
                      </p>
                    </div>
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => setSheetFor(activity)}
                      icon={<FileText aria-hidden="true" className="h-4 w-4" />}
                    >
                      Adicionar folha
                    </Button>
                  </header>

                  {sheets.length === 0 ? (
                    <p className="muted mt-2">
                      Nenhuma folha ainda. Adicione a folha-base e a versão
                      personalizada para comparar.
                    </p>
                  ) : base.length && adapted.length ? (
                    <div className="mt-4 grid gap-6 lg:grid-cols-2">
                      <div className="space-y-3">
                        <p className="text-sm font-bold text-ink-soft">Folha-base</p>
                        {base.map((sheet) => (
                          <SheetCard
                            key={sheet.id}
                            sheet={sheet}
                            approving={busy === sheet.id}
                            onApprove={(item) => void handleApprove(item)}
                            onPrintCopy={(item) => void handlePrintCopy(item)}
                          />
                        ))}
                      </div>
                      <div className="space-y-3">
                        <p className="text-sm font-bold text-ink-soft">
                          Versões personalizadas
                        </p>
                        {adapted.map((sheet) => (
                          <SheetCard
                            key={sheet.id}
                            sheet={sheet}
                            approving={busy === sheet.id}
                            onApprove={(item) => void handleApprove(item)}
                            onPrintCopy={(item) => void handlePrintCopy(item)}
                          />
                        ))}
                      </div>
                    </div>
                  ) : (
                    <div className="mt-4 space-y-4">
                      {sheets.map((sheet) => (
                        <SheetCard
                          key={sheet.id}
                          sheet={sheet}
                          approving={busy === sheet.id}
                          onApprove={(item) => void handleApprove(item)}
                          onPrintCopy={(item) => void handlePrintCopy(item)}
                        />
                      ))}
                    </div>
                  )}
                </section>
              );
            })}
          </div>
        )}
      </section>

      {activityOpen ? (
        <ActivityForm
          simulation={simulation}
          submitting={busy === "activity"}
          onSubmit={(input) => void handleCreateActivity(input)}
          onClose={() => setActivityOpen(false)}
        />
      ) : null}

      {sheetFor ? (
        <SheetForm
          activity={sheetFor}
          students={students}
          lessonId={lessonId}
          baseSheet={activityWith(sheetFor.id).find((sheet) => sheet.kind === "BASE") ?? null}
          submitting={busy === `sheet:${sheetFor.id}`}
          onSubmit={(input) => void handleCreateSheet(sheetFor, input)}
          onClose={() => setSheetFor(null)}
        />
      ) : null}

      <Modal
        open={Boolean(copy)}
        title={copy ? copy.title : "Cópia do aluno"}
        description={copy ? "Somente o conteúdo da atividade. A visão do professor fica de fora." : undefined}
        onClose={() => setCopy(null)}
        footer={
          <>
            <Button variant="secondary" onClick={() => setCopy(null)}>
              Fechar
            </Button>
            <Button
              onClick={() => window.print()}
              icon={<Printer aria-hidden="true" className="h-4 w-4" />}
            >
              Imprimir
            </Button>
          </>
        }
      >
        {copy ? <SheetBody content={copy.content} /> : null}
      </Modal>
    </div>
  );
}