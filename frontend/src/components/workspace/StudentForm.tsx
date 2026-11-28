"use client";

import { ArrowLeft, ShieldCheck } from "lucide-react";
import { useEffect, useId, useState, type ReactNode } from "react";

import {
  ApiRequestError,
  createStudent,
  previewPrivacy,
  updateStudent,
  type PreviewPrivacyResponse,
  type StudentDraft,
} from "../../lib/api";
import { cn } from "../../lib/cn";
import { BARRIER_LABELS, studentName } from "../../lib/labels";
import { AVATAR_COUNT } from "../../lib/room";
import type { StudentProfile } from "../../types/domain";
import { Button } from "../ui/Button";
import { Modal } from "../ui/Modal";

const NO_PROFILE = "Acompanhamento pedagógico";
// Aviso técnico do servidor, dito do jeito de quem usa.
const NOTE_LABELS: Record<string, string> = {
  "Regras locais sem NER. Revise nomes e identificadores indiretos.":
    "A retirada usa regras automáticas e pode deixar passar um apelido ou um nome incomum. Leia a coluna da direita com atenção.",
};

interface Draft {
  name: string;
  mastered: string;
  barriers: string;
  supports: string;
  observations: string;
  triggers: string;
  profile: string;
  avatar: number;
}

function lines(text: string): string[] {
  return text
    .split("\n")
    .map((line) => line.trim())
    .filter(Boolean)
    .slice(0, 12);
}

function fromTeacher(pattern: StudentProfile["gap_map"]["error_patterns"][number]): boolean {
  return pattern.evidence.every((item) => item.source === "teacher_observation");
}

function initial(student: StudentProfile | null, name: string, avatar: number): Draft {
  return {
    name,
    mastered: student?.gap_map.mastered_skills.join("\n") ?? "",
    barriers:
      student?.gap_map.error_patterns
        .filter(fromTeacher)
        .map((pattern) => pattern.topic)
        .join("\n") ?? "",
    supports: student?.gap_map.recommended_scaffolding.join("\n") ?? "",
    observations: student?.teacher_observations ?? "",
    triggers: student?.sensory_triggers.join("\n") ?? "",
    profile: student && student.cognitive_profile !== NO_PROFILE ? student.cognitive_profile : "",
    avatar,
  };
}

function toApi(draft: Draft): StudentDraft {
  return {
    studentName: draft.name.trim(),
    cognitiveProfile: draft.profile.trim(),
    teacherObservations: draft.observations.trim(),
    sensoryTriggers: lines(draft.triggers),
    masteredSkills: lines(draft.mastered),
    barriers: lines(draft.barriers),
    supports: lines(draft.supports),
  };
}

/** Realça os tokens que entraram no lugar de nomes e documentos. */
function Tokens({ text }: { text: string }) {
  return (
    <>
      {text.split(/(\[[A-Z_0-9]+\])/g).map((part, index) =>
        /^\[[A-Z_0-9]+\]$/.test(part) ? <mark key={index}>{part}</mark> : part,
      )}
    </>
  );
}

function Area({
  label,
  hint,
  value,
  rows = 3,
  onChange,
}: {
  label: string;
  hint: string;
  value: string;
  rows?: number;
  onChange: (value: string) => void;
}) {
  const id = useId();
  return (
    <div>
      <label htmlFor={id} className="field-label">
        {label}
      </label>
      <textarea
        id={id}
        className="field"
        rows={rows}
        maxLength={3000}
        aria-describedby={`${id}-dica`}
        value={value}
        onChange={(event) => onChange(event.target.value)}
      />
      <p id={`${id}-dica`} className="mt-1 text-sm text-ink-soft">
        {hint}
      </p>
    </div>
  );
}

function Compare({ label, before, after }: { label: string; before: string[]; after: string[] }) {
  if (!before.length) return null;
  return (
    <div className="grid gap-x-6 gap-y-1 border-t border-line py-3 sm:grid-cols-[9rem_1fr_1fr]">
      <dt className="font-bold">{label}</dt>
      <dd className="text-ink-soft">
        <span className="sr-only">Você escreveu: </span>
        {before.map((line) => (
          <span key={line} className="block">
            {line}
          </span>
        ))}
      </dd>
      <dd>
        <span className="sr-only">Fica guardado: </span>
        {after.map((line, index) => (
          <span key={`${line}-${index}`} className="block">
            <Tokens text={line} />
          </span>
        ))}
      </dd>
    </div>
  );
}

/** Cadastro e edição de um aluno acompanhado, com a conferência de privacidade antes de salvar. */
export function StudentForm({
  open,
  classroomId,
  student,
  knownName,
  avatar,
  onClose,
  onSaved,
}: {
  open: boolean;
  classroomId: string;
  /** Perfil em edição; nulo para um aluno novo. */
  student: StudentProfile | null;
  knownName: string;
  avatar: number;
  onClose: () => void;
  onSaved: (student: StudentProfile, name: string, avatar: number) => void;
}) {
  const base = useId();
  const [draft, setDraft] = useState<Draft>(() => initial(student, knownName, avatar));
  const [exam, setExam] = useState<File | null>(null);
  const [preview, setPreview] = useState<PreviewPrivacyResponse | null>(null);
  const [reviewed, setReviewed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setDraft(initial(student, knownName, avatar));
    setExam(null);
    setPreview(null);
    setReviewed(false);
    setError(null);
  }, [open, student, knownName, avatar]);

  const set = (key: keyof Draft) => (value: string) =>
    setDraft((current) => ({ ...current, [key]: value }));
  const api = toApi(draft);
  const hasContent = Boolean(
    api.masteredSkills?.length ||
      api.barriers?.length ||
      api.supports?.length ||
      api.teacherObservations ||
      exam ||
      student,
  );
  const fromExam = student?.gap_map.error_patterns.filter((pattern) => !fromTeacher(pattern)) ?? [];

  const fail = (cause: unknown, fallback: string) =>
    setError(cause instanceof ApiRequestError ? cause.message : fallback);

  const check = async () => {
    if (!hasContent) {
      setError("Escreva ao menos uma barreira, um apoio ou uma observação sobre o aluno.");
      return;
    }
    setBusy(true);
    setError(null);
    try {
      setPreview(await previewPrivacy({ ...api, examFile: exam, studentId: student?.id }));
      setReviewed(false);
    } catch (cause) {
      fail(cause, "Não foi possível conferir o texto. Tente de novo.");
    } finally {
      setBusy(false);
    }
  };

  const save = async () => {
    setBusy(true);
    setError(null);
    try {
      const response = student
        ? await updateStudent(student.id, { ...api, reviewed: true })
        : await createStudent({
            ...api,
            classroomId,
            cognitiveProfile: api.cognitiveProfile ?? "",
            examFile: exam,
            reviewed: true,
          });
      onSaved(response.student, draft.name.trim(), draft.avatar);
    } catch (cause) {
      fail(cause, "Não foi possível salvar o aluno. Tente de novo.");
    } finally {
      setBusy(false);
    }
  };

  const removed = preview
    ? Object.values(preview.privacy.entity_counts).reduce((total, value) => total + value, 0) +
      preview.exam_preview.pages.reduce(
        (total, page) => total + page.entities_removed.length,
        0,
      )
    : 0;

  let body: ReactNode;
  if (preview) {
    const alias = studentName(preview.pseudonym);
    const fields = preview.fields;
    body = (
      <div className="space-y-4">
        <p className="flex items-start gap-2">
          <ShieldCheck aria-hidden="true" className="mt-0.5 h-5 w-5 shrink-0 text-board" />
          <span>
            {draft.name.trim() ? (
              <>
                O nome <strong>{draft.name.trim()}</strong> fica só neste navegador.{" "}
              </>
            ) : null}
            No sistema e para a IA, este aluno é <strong>{alias}</strong>.{" "}
            {removed === 0
              ? "Nenhum nome ou documento foi encontrado no texto."
              : removed === 1
                ? "Um trecho foi trocado por um marcador."
                : `${removed} trechos foram trocados por marcadores.`}
          </span>
        </p>
        <dl className="border-b border-line">
          <div className="hidden gap-x-6 pb-2 text-sm font-bold sm:grid sm:grid-cols-[9rem_1fr_1fr]">
            <span />
            <span>Você escreveu</span>
            <span>Fica guardado e vai para a IA</span>
          </div>
          <Compare label="Já faz bem" before={api.masteredSkills ?? []} after={fields.mastered_skills} />
          <Compare label="Barreiras" before={api.barriers ?? []} after={fields.barriers} />
          <Compare label="Apoios" before={api.supports ?? []} after={fields.supports} />
          <Compare
            label="Observações"
            before={api.teacherObservations ? [api.teacherObservations] : []}
            after={[fields.teacher_observations]}
          />
          <Compare label="Gatilhos" before={api.sensoryTriggers ?? []} after={fields.sensory_triggers} />
          <Compare
            label="Perfil"
            before={api.cognitiveProfile ? [api.cognitiveProfile] : []}
            after={[fields.cognitive_profile]}
          />
        </dl>
        {preview.exam_preview.pages.length ? (
          <details>
            <summary className="cursor-pointer font-bold">
              Ver como a prova fica depois da retirada de nomes
            </summary>
            <pre className="mt-2 max-h-56 overflow-auto whitespace-pre-wrap rounded-card border border-line bg-paper p-3 font-sans text-sm">
              {preview.exam_preview.pages.map((page) => page.sanitized_text).join("\n\n")}
            </pre>
          </details>
        ) : null}
        {preview.privacy.residual_risk_notes.map((note) => (
          <p key={note} className="notice notice-warn">
            {NOTE_LABELS[note] ?? note}
          </p>
        ))}
        <label className="notice notice-warn flex cursor-pointer items-start gap-3 font-bold">
          <input
            type="checkbox"
            className="mt-0.5 h-5 w-5 shrink-0"
            checked={reviewed}
            onChange={(event) => setReviewed(event.target.checked)}
          />
          Li a coluna da direita e não há nome nem documento de aluno nela.
        </label>
      </div>
    );
  } else {
    body = (
      <div className="space-y-5">
        <div>
          <label htmlFor={`${base}-nome`} className="field-label">
            Nome
          </label>
          <input
            id={`${base}-nome`}
            className="field"
            maxLength={120}
            autoComplete="off"
            aria-describedby={`${base}-nome-dica`}
            value={draft.name}
            onChange={(event) => set("name")(event.target.value)}
          />
          <p id={`${base}-nome-dica`} className="mt-1 text-sm text-ink-soft">
            Fica só neste navegador, para você reconhecer o aluno. O sistema
            guarda e mostra à IA um apelido neutro, como Aluno D.
          </p>
        </div>
        <Area
          label="Já faz bem"
          hint="O que o aluno resolve sem ajuda. Um item por linha."
          value={draft.mastered}
          onChange={set("mastered")}
        />
        <Area
          label="Barreiras"
          hint="Onde costuma travar: enunciado longo, frações, barulho, perder o foco. Uma por linha."
          value={draft.barriers}
          onChange={set("barriers")}
        />
        {fromExam.length ? (
          <p className="text-sm text-ink-soft">
            <strong className="text-ink">Já visto na prova enviada: </strong>
            {fromExam
              .map((pattern) => `${pattern.topic} (${BARRIER_LABELS[pattern.barrier_type]})`)
              .join("; ")}
            . Continua no perfil.
          </p>
        ) : null}
        <Area
          label="Apoios que funcionam"
          hint="O que já ajudou: sentar perto do quadro, roteiro em passos. Um por linha, até quatro."
          value={draft.supports}
          onChange={set("supports")}
        />
        <fieldset className="space-y-5 border-t-2 border-ink pt-3">
          <legend className="float-left w-full font-display text-xl font-bold">Adicionais</legend>
          <div className="clear-both space-y-5 pt-2">
            <Area
              label="Observações"
              hint="O que mais ajuda a entender como o aluno acompanha a aula."
              value={draft.observations}
              onChange={set("observations")}
            />
            <Area
              label="Gatilhos sensoriais"
              hint="Sons, luzes ou situações que desorganizam o aluno. Um por linha."
              rows={2}
              value={draft.triggers}
              onChange={set("triggers")}
            />
            <div>
              <label htmlFor={`${base}-perfil`} className="field-label">
                Perfil ou laudo, se houver
              </label>
              <input
                id={`${base}-perfil`}
                className="field"
                maxLength={200}
                placeholder="TEA nível 1, dislexia, defasagem em frações"
                value={draft.profile}
                onChange={(event) => set("profile")(event.target.value)}
              />
            </div>
            {student ? null : (
              <div>
                <label htmlFor={`${base}-prova`} className="field-label">
                  Prova corrigida em PDF, se tiver
                </label>
                <input
                  id={`${base}-prova`}
                  type="file"
                  accept="application/pdf"
                  className="mt-1 block w-full text-sm"
                  aria-describedby={`${base}-prova-dica`}
                  onChange={(event) => setExam(event.target.files?.[0] ?? null)}
                />
                <p id={`${base}-prova-dica`} className="mt-1 text-sm text-ink-soft">
                  Das questões erradas sai um mapa de lacunas com a evidência ao lado.
                </p>
              </div>
            )}
          </div>
        </fieldset>
        <fieldset className="border-t-2 border-ink pt-3">
          <legend className="float-left w-full font-display text-xl font-bold">
            Como aparece no mapa
          </legend>
          <div className="clear-both flex flex-wrap gap-2 pt-3" role="radiogroup" aria-label="Figura no mapa da sala">
            {Array.from({ length: AVATAR_COUNT }, (_, index) => index + 1).map((option) => (
              <label
                key={option}
                className={cn(
                  "cursor-pointer rounded-control border-2 p-1",
                  draft.avatar === option
                    ? "border-board bg-board-tint"
                    : "border-transparent hover:border-line-strong",
                )}
              >
                <input
                  type="radio"
                  name={`${base}-figura`}
                  className="sr-only"
                  checked={draft.avatar === option}
                  onChange={() => setDraft((current) => ({ ...current, avatar: option }))}
                />
                <img
                  src={`/sala/aluno-${option}.png`}
                  alt={`Figura ${option}`}
                  className="h-12 w-12 object-contain"
                />
              </label>
            ))}
          </div>
        </fieldset>
      </div>
    );
  }

  return (
    <Modal
      open={open}
      onClose={onClose}
      title={
        preview
          ? "Confira o que fica guardado"
          : student
            ? `Editar ${studentName(student.pseudonym)}`
            : "Cadastrar aluno"
      }
      description={
        preview
          ? "Nada foi salvo ainda. Nomes e documentos foram trocados por marcadores."
          : "Escreva como você falaria com um colega. Antes de salvar, você confere o texto sem nomes."
      }
      footer={
        preview ? (
          <>
            <Button
              variant="secondary"
              onClick={() => setPreview(null)}
              icon={<ArrowLeft aria-hidden="true" className="h-4 w-4" />}
            >
              Voltar e corrigir
            </Button>
            <Button onClick={() => void save()} disabled={!reviewed} isLoading={busy}>
              Salvar aluno
            </Button>
          </>
        ) : (
          <>
            <Button variant="secondary" onClick={onClose}>
              Fechar sem salvar
            </Button>
            <Button onClick={() => void check()} isLoading={busy}>
              Conferir antes de salvar
            </Button>
          </>
        )
      }
    >
      {body}
      {error ? (
        <p role="alert" className="notice notice-error mt-4">
          {error}
        </p>
      ) : null}
    </Modal>
  );
}
