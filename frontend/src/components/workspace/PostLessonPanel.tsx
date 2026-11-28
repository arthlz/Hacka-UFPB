"use client";

import { Check, FileAudio, Mic, ShieldCheck, Square, Trash2, X } from "lucide-react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import {
  ApiRequestError,
  createPostLesson,
  decidePeiSuggestion,
  deletePostLesson,
  getPostLesson,
  previewPostLesson,
  type PostLessonPreviewResponse,
  type SimulationRecord,
} from "../../lib/api";
import {
  ACCOUNT_SOURCE_LABELS,
  AUTONOMY_LABELS,
  BASIS_KIND_LABELS,
  OUTCOME_LABELS,
  SUGGESTION_STATUS_LABELS,
  studentName,
} from "../../lib/labels";
import type {
  MicroAdaptation,
  PeiSuggestion,
  PostLessonRecord,
} from "../../types/domain";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";
import { useToast } from "../ui/Toast";

type Outcome = "YES" | "PARTIALLY" | "NO";

interface AdaptEntry {
  applied: boolean;
  worked: Outcome | "";
  note: string;
}

interface PartEntry {
  attended: boolean;
  participated: Outcome | "";
  completed: Outcome | "";
  neededSupport: "" | "yes" | "no";
  note: string;
}

function messageOf(error: unknown): string {
  if (error instanceof ApiRequestError) return error.message;
  return "Não foi possível concluir. Tente de novo.";
}

function adaptationById(simulation: SimulationRecord, id: string): MicroAdaptation | null {
  for (const page of simulation.judge_output?.page_by_page_plan ?? []) {
    const found = page.micro_adaptations.find((item) => item.id === id);
    if (found) return found;
  }
  return null;
}

function SuggestionCard({
  suggestion,
  simulation,
  deciding,
  onDecide,
}: {
  suggestion: PeiSuggestion;
  simulation: SimulationRecord;
  deciding: boolean;
  onDecide: (suggestion: PeiSuggestion, decision: "APPROVED" | "REJECTED") => void;
}) {
  const status = SUGGESTION_STATUS_LABELS[suggestion.status] ?? suggestion.status;
  const tone =
    suggestion.status === "APPROVED"
      ? "success"
      : suggestion.status === "REJECTED"
        ? "danger"
        : "warning";
  const bases = suggestion.basis.map((item) => {
    const kind = BASIS_KIND_LABELS[item.kind] ?? item.kind;
    if (item.kind === "ADAPTATION" && item.adaptation_id) {
      const adaptation = adaptationById(simulation, item.adaptation_id);
      return adaptation
        ? `${kind}: ${adaptation.action_title} (página ${adaptation.page_index})`
        : kind;
    }
    if (item.excerpt) return `${kind}: “${item.excerpt}”`;
    return kind;
  });

  return (
    <li className="rounded-card border border-line bg-sheet p-4">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <strong>{studentName(suggestion.pseudonym)}</strong>
            <Badge tone={tone}>{status}</Badge>
            {suggestion.autonomy ? (
              <Badge tone="info">{AUTONOMY_LABELS[suggestion.autonomy] ?? suggestion.autonomy}</Badge>
            ) : null}
          </div>
          <p className="mt-2">{suggestion.text}</p>
          {bases.length ? (
            <p className="muted mt-2">
              Com base em: {bases.join("; ")}.
            </p>
          ) : null}
        </div>
        {suggestion.status === "PENDING" ? (
          <div className="flex shrink-0 gap-2">
            <Button
              size="sm"
              onClick={() => onDecide(suggestion, "APPROVED")}
              isLoading={deciding}
              icon={<Check aria-hidden="true" className="h-4 w-4" />}
            >
              Aprovar
            </Button>
            <Button
              size="sm"
              variant="ghost"
              onClick={() => onDecide(suggestion, "REJECTED")}
              disabled={deciding}
              icon={<X aria-hidden="true" className="h-4 w-4" />}
            >
              Rejeitar
            </Button>
          </div>
        ) : null}
      </div>
    </li>
  );
}

/** Registro pós-aula: relato por texto ou fala, o que foi aplicado e sugestões para o PEI. */
export function PostLessonPanel({ simulation }: { simulation: SimulationRecord }) {
  const { push } = useToast();
  const [record, setRecord] = useState<PostLessonRecord | null>(null);
  const [mode, setMode] = useState<"loading" | "create" | "view">("loading");
  const [loadError, setLoadError] = useState<string | null>(null);

  const [accountSource, setAccountSource] = useState<"TEXT" | "AUDIO">("TEXT");
  const [account, setAccount] = useState("");
  const [audioFile, setAudioFile] = useState<File | null>(null);
  const [recording, setRecording] = useState(false);
  const [previewing, setPreviewing] = useState(false);
  const [preview, setPreview] = useState<PostLessonPreviewResponse | null>(null);
  const [reviewed, setReviewed] = useState(false);

  const [duration, setDuration] = useState("");
  const [notCovered, setNotCovered] = useState<number[]>([]);
  const [unforeseen, setUnforeseen] = useState("");

  const [adaptations, setAdaptations] = useState<Record<string, AdaptEntry>>({});
  const [participation, setParticipation] = useState<Record<string, PartEntry>>({});
  const [submitting, setSubmitting] = useState(false);
  const [confirmingDelete, setConfirmingDelete] = useState(false);

  const recorder = useRef<MediaRecorder | null>(null);
  const chunks = useRef<Blob[]>([]);

  const planAdaptations = useMemo(
    () =>
      (simulation.judge_output?.page_by_page_plan ?? []).flatMap(
        (page) => page.micro_adaptations,
      ),
    [simulation],
  );
  const pages = simulation.lesson.pages;
  const students = simulation.students;

  const load = useCallback(async () => {
    try {
      setRecord(await getPostLesson(simulation.id));
      setMode("view");
    } catch (cause) {
      if (cause instanceof ApiRequestError && cause.status === 404) {
        setMode("create");
      } else {
        setLoadError(messageOf(cause));
      }
    }
  }, [simulation.id]);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    setParticipation(
      Object.fromEntries(
        students.map((student) => [
          student.id,
          { attended: true, participated: "", completed: "", neededSupport: "", note: "" },
        ]),
      ),
    );
  }, [students]);

  const startRecording = async () => {
    if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === "undefined") {
      push("Gravação não está disponível neste navegador. Envie um arquivo de áudio.", "danger");
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const next = new MediaRecorder(stream);
      chunks.current = [];
      next.ondataavailable = (event) => {
        if (event.data.size) chunks.current.push(event.data);
      };
      next.onstop = () => {
        stream.getTracks().forEach((track) => track.stop());
        const blob = new Blob(chunks.current, {
          type: next.mimeType || "audio/webm",
        });
        setAudioFile(new File([blob], "relato.webm", { type: blob.type }));
        setRecording(false);
      };
      recorder.current = next;
      next.start();
      setRecording(true);
    } catch {
      push("Não foi possível acessar o microfone.", "danger");
    }
  };

  const stopRecording = () => recorder.current?.stop();

  const runPreview = async () => {
    if (accountSource === "AUDIO" && !audioFile) {
      push("Grave a fala ou escolha um arquivo de áudio primeiro.", "danger");
      return;
    }
    setPreviewing(true);
    try {
      const response = await previewPostLesson(simulation.id, {
        account: accountSource === "TEXT" ? account : undefined,
        audioFile: accountSource === "AUDIO" ? (audioFile ?? undefined) : undefined,
      });
      setPreview(response);
      setReviewed(false);
    } catch (cause) {
      push(messageOf(cause), "danger");
    } finally {
      setPreviewing(false);
    }
  };

  const anyNote = [
    ...Object.values(adaptations).map((entry) => entry.note),
    ...Object.values(participation).map((entry) => entry.note),
  ].some((note) => note.trim());
  const hasFreeText = Boolean(
    account.trim() ||
      unforeseen.trim() ||
      anyNote ||
      (accountSource === "AUDIO" && Boolean(preview?.privacy.sanitized_text)),
  );
  const participationChanged = Object.values(participation).some(
    (entry) =>
      !entry.attended ||
      entry.participated ||
      entry.completed ||
      entry.neededSupport ||
      entry.note.trim(),
  );
  const audioReady =
    accountSource === "TEXT" ? true : Boolean(audioFile && preview);
  const hasSomething = Boolean(
    account.trim() ||
      unforeseen.trim() ||
      Object.keys(adaptations).length ||
      participationChanged ||
      notCovered.length ||
      duration ||
      (accountSource === "AUDIO" && audioFile),
  );
  const canSubmit = audioReady && hasSomething && !(hasFreeText && !reviewed);

  const submit = async () => {
    setSubmitting(true);
    try {
      const response = await createPostLesson(simulation.id, {
        account:
          accountSource === "AUDIO"
            ? (preview?.privacy.sanitized_text ?? null)
            : account.trim() || null,
        account_source: accountSource,
        transcript: accountSource === "AUDIO" ? (preview?.transcript ?? null) : null,
        reviewed: Boolean(!hasFreeText || reviewed),
        actual_duration_minutes: duration ? Number(duration) : null,
        not_covered_pages: notCovered,
        unforeseen: unforeseen.trim() || null,
        adaptations: Object.entries(adaptations).map(([id, entry]) => ({
          adaptation_id: id,
          applied: entry.applied,
          worked: entry.applied && entry.worked ? entry.worked : null,
          note: entry.note.trim() || null,
        })),
        participation: Object.entries(participation).map(([id, entry]) => ({
          student_id: id,
          attended: entry.attended,
          participated: entry.participated || null,
          completed_activity: entry.completed || null,
          needed_support:
            entry.neededSupport === "" ? null : entry.neededSupport === "yes",
          note: entry.note.trim() || null,
        })),
      });
      setRecord(response.record);
      setMode("view");
      if (response.pei_generation.status !== "ok") {
        push("Registro salvo. As sugestões para o PEI não foram geradas agora.", "warning");
      } else {
        push("Registro pós-aula salvo.", "success");
      }
    } catch (cause) {
      push(messageOf(cause), "danger");
    } finally {
      setSubmitting(false);
    }
  };

  const handleDecide = async (
    suggestion: PeiSuggestion,
    decision: "APPROVED" | "REJECTED",
  ) => {
    try {
      const updated = await decidePeiSuggestion(suggestion.id, decision);
      setRecord((current) =>
        current
          ? {
              ...current,
              pei_suggestions: current.pei_suggestions.map((item) =>
                item.id === updated.id ? updated : item,
              ),
            }
          : current,
      );
      push(
        decision === "APPROVED"
          ? "Sugestão aprovada e registrada no PEI do aluno."
          : "Sugestão rejeitada.",
        "success",
      );
    } catch (cause) {
      push(messageOf(cause), "danger");
    }
  };

  const handleDelete = async () => {
    try {
      await deletePostLesson(simulation.id);
      setRecord(null);
      setMode("create");
      setPreview(null);
      setReviewed(false);
      setConfirmingDelete(false);
      push("Registro removido. Você pode registrar de novo.", "info");
    } catch (cause) {
      push(messageOf(cause), "danger");
    }
  };

  if (mode === "loading") {
    return <p className="text-ink-soft" aria-live="polite">Abrindo o registro pós-aula…</p>;
  }

  if (loadError) {
    return (
      <div role="alert" className="notice notice-error max-w-2xl space-y-3">
        <p className="font-bold">Não foi possível abrir o registro pós-aula.</p>
        <p>{loadError}</p>
        <Button size="sm" variant="secondary" onClick={() => void load()}>
          Tentar de novo
        </Button>
      </div>
    );
  }

  if (mode === "view" && record) {
    const adaptationTitles = new Map(
      planAdaptations.map((item) => [item.id, item]),
    );
    return (
      <div className="space-y-8">
        <section aria-labelledby="relato-titulo">
          <div className="flex flex-wrap items-start justify-between gap-3">
            <div>
              <h3 id="relato-titulo" className="font-display text-xl font-bold">
                Como foi a aula
              </h3>
              <p className="muted">
                {ACCOUNT_SOURCE_LABELS[record.account_source] ?? record.account_source}
                {record.transcript
                  ? ` · ${Math.round(record.transcript.duration_s)} s de fala`
                  : ""}
              </p>
            </div>
            <div className="flex shrink-0 gap-2">
              {confirmingDelete ? (
                <>
                  <Button
                    size="sm"
                    variant="danger"
                    onClick={() => void handleDelete()}
                  >
                    Confirmar remoção
                  </Button>
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => setConfirmingDelete(false)}
                  >
                    Cancelar
                  </Button>
                </>
              ) : (
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => setConfirmingDelete(true)}
                  icon={<Trash2 aria-hidden="true" className="h-4 w-4" />}
                >
                  Remover registro
                </Button>
              )}
            </div>
          </div>

          {record.account ? (
            <p className="surface mt-4 whitespace-pre-wrap">{record.account}</p>
          ) : (
            <p className="muted mt-4">Sem relato escrito ou falado.</p>
          )}

          <dl className="mt-4 grid gap-x-8 gap-y-2 text-sm sm:grid-cols-2">
            <div>
              <dt className="font-bold">Duração real</dt>
              <dd className="text-ink-soft">
                {record.actual_duration_minutes
                  ? `${record.actual_duration_minutes} min`
                  : "Não informada"}
              </dd>
            </div>
            <div>
              <dt className="font-bold">Páginas não cobertas</dt>
              <dd className="text-ink-soft">
                {record.not_covered_pages.length
                  ? record.not_covered_pages.map((page) => `Página ${page}`).join(", ")
                  : "Nenhuma"}
              </dd>
            </div>
            {record.unforeseen ? (
              <div className="sm:col-span-2">
                <dt className="font-bold">O que mudou em relação ao planejado</dt>
                <dd className="mt-1 whitespace-pre-wrap text-ink-soft">
                  {record.unforeseen}
                </dd>
              </div>
            ) : null}
          </dl>
        </section>

        {record.adaptations.length ? (
          <section aria-labelledby="aplicadas-titulo">
            <h3 id="aplicadas-titulo" className="font-display text-xl font-bold">
              Adaptações
            </h3>
            <ul className="mt-3 space-y-2">
              {record.adaptations.map((entry) => {
                const adaptation = adaptationTitles.get(entry.adaptation_id);
                return (
                  <li key={entry.adaptation_id} className="flex items-start gap-3 text-sm">
                    <Badge tone={entry.applied ? "success" : "neutral"}>
                      {entry.applied ? "Aplicada" : "Não aplicada"}
                    </Badge>
                    <span>
                      {adaptation ? (
                        <>
                          <strong>{adaptation.action_title}</strong>
                          {` (página ${adaptation.page_index})`}
                        </>
                      ) : (
                        entry.adaptation_id
                      )}
                      {entry.applied && entry.worked ? (
                        <> — {OUTCOME_LABELS[entry.worked] ?? entry.worked}</>
                      ) : null}
                      {entry.note ? <span className="text-ink-soft"> — {entry.note}</span> : null}
                    </span>
                  </li>
                );
              })}
            </ul>
          </section>
        ) : null}

        {record.participation.length ? (
          <section aria-labelledby="participacao-titulo">
            <h3 id="participacao-titulo" className="font-display text-xl font-bold">
              Alunos
            </h3>
            <ul className="mt-3 divide-y divide-line">
              {record.participation.map((entry) => (
                <li key={entry.student_id} className="py-2 text-sm">
                  <strong>
                    {entry.pseudonym ? studentName(entry.pseudonym) : entry.student_id}
                  </strong>
                  {!entry.attended ? " — faltou" : ""}
                  {entry.participated ? (
                    <> — participou: {OUTCOME_LABELS[entry.participated] ?? entry.participated}</>
                  ) : null}
                  {entry.completed_activity ? (
                    <>
                      {" "}
                      — atividade: {OUTCOME_LABELS[entry.completed_activity] ?? entry.completed_activity}
                    </>
                  ) : null}
                  {entry.needed_support != null ? (
                    <> — {entry.needed_support ? "precisou de apoio" : "sem apoio extra"}</>
                  ) : null}
                  {entry.note ? <span className="text-ink-soft"> — {entry.note}</span> : null}
                </li>
              ))}
            </ul>
          </section>
        ) : null}

        <section aria-labelledby="sugestoes-titulo">
          <h3 id="sugestoes-titulo" className="font-display text-xl font-bold">
            Sugestões para o PEI
          </h3>
          <p className="mt-1 max-w-3xl text-ink-soft">
            Propostas a partir do que você registrou. Só valem depois da sua decisão;
            as aprovadas entram no PEI do aluno.
          </p>
          {record.pei_suggestions.length ? (
            <ul className="mt-4 space-y-3">
              {record.pei_suggestions.map((suggestion) => (
                <SuggestionCard
                  key={suggestion.id}
                  suggestion={suggestion}
                  simulation={simulation}
                  deciding={false}
                  onDecide={(item, decision) => void handleDecide(item, decision)}
                />
              ))}
            </ul>
          ) : (
            <p className="muted mt-4">
              Nenhuma sugestão foi gerada para este registro.
            </p>
          )}
        </section>

        <p className="max-w-3xl text-sm text-ink-soft">{record.disclaimer}</p>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      <section aria-labelledby="relato-novo-titulo">
        <h3 id="relato-novo-titulo" className="font-display text-xl font-bold">
          Como foi a aula
        </h3>
        <p className="mt-1 max-w-3xl text-ink-soft">
          Conte por texto ou fala. Nomes e documentos são retirados antes de qualquer
          leitura; você confere o relato limpo antes de salvar.
        </p>

        <div role="tablist" aria-label="Forma do relato" className="mt-4 flex gap-1">
          {(["TEXT", "AUDIO"] as const).map((source) => (
            <button
              key={source}
              type="button"
              role="tab"
              aria-selected={accountSource === source}
              className={`min-h-11 rounded-control px-4 py-2 text-base font-bold ${
                accountSource === source
                  ? "bg-board text-white"
                  : "text-ink-soft hover:text-ink"
              }`}
              onClick={() => {
                setAccountSource(source);
                setPreview(null);
              }}
            >
              {ACCOUNT_SOURCE_LABELS[source]}
            </button>
          ))}
        </div>

        <div className="mt-4 space-y-3">
          {accountSource === "TEXT" ? (
            <div>
              <label className="field-label" htmlFor="relato-texto">
                Relato da aula
              </label>
              <textarea
                id="relato-texto"
                className="field min-h-40"
                value={account}
                onChange={(event) => {
                  setAccount(event.target.value);
                  setPreview(null);
                }}
                placeholder="A turma acompanhou bem a página 3, mas a página 6 ficou para a próxima aula…"
              />
            </div>
          ) : (
            <div className="surface space-y-3">
              <div className="flex flex-wrap items-center gap-3">
                {recording ? (
                  <Button
                    variant="danger"
                    onClick={stopRecording}
                    icon={<Square aria-hidden="true" className="h-4 w-4" />}
                  >
                    Parar de gravar
                  </Button>
                ) : (
                  <Button
                    variant="secondary"
                    onClick={() => void startRecording()}
                    icon={<Mic aria-hidden="true" className="h-4 w-4" />}
                  >
                    Gravar fala
                  </Button>
                )}
                <label className="inline-flex cursor-pointer items-center gap-2 rounded-control border border-line-strong bg-sheet px-4 py-2 text-base font-bold text-ink hover:border-board hover:text-board">
                  <FileAudio aria-hidden="true" className="h-4 w-4" />
                  Escolher arquivo de áudio
                  <input
                    type="file"
                    accept="audio/*"
                    className="sr-only"
                    onChange={(event) => {
                      setAudioFile(event.target.files?.[0] ?? null);
                      setPreview(null);
                    }}
                  />
                </label>
              </div>
              {audioFile ? (
                <p className="text-sm text-ink-soft">
                  Áudio pronto: {audioFile.name}
                </p>
              ) : null}
            </div>
          )}

          <Button
            variant="secondary"
            onClick={() => void runPreview()}
            isLoading={previewing}
            disabled={
              (accountSource === "AUDIO" && !audioFile) ||
              (accountSource === "TEXT" && !account.trim())
            }
            icon={<ShieldCheck aria-hidden="true" className="h-4 w-4" />}
          >
            Conferir a retirada de nomes e documentos
          </Button>

          {preview ? (
            <div className="space-y-3 rounded-card border border-board-line bg-board-tint/70 p-4">
              <p className="font-bold text-board">
                É assim que o relato fica depois da retirada.
              </p>
              <pre className="max-h-64 overflow-auto whitespace-pre-wrap rounded-card border border-line bg-sheet p-3 font-sans text-sm">
                {preview.privacy.sanitized_text}
              </pre>
              {preview.unlinked_mentions.length ? (
                <p className="text-sm text-ink-soft">
                  Pessoas citadas que o sistema não liga a um perfil:{" "}
                  {preview.unlinked_mentions.join(", ")}. Confira antes de salvar.
                </p>
              ) : null}
              <label className="flex cursor-pointer items-start gap-3 font-bold">
                <input
                  type="checkbox"
                  className="mt-0.5 h-5 w-5 shrink-0"
                  checked={reviewed}
                  onChange={(event) => setReviewed(event.target.checked)}
                />
                Li o relato acima e não encontrei dado que identifique o aluno.
              </label>
            </div>
          ) : null}
        </div>
      </section>

      <section aria-labelledby="aconteceu-titulo">
        <h3 id="aconteceu-titulo" className="font-display text-xl font-bold">
          O que aconteceu
        </h3>
        <div className="mt-4 grid gap-4 sm:grid-cols-2">
          <div>
            <label className="field-label" htmlFor="duracao-real">
              Duração real (min)
            </label>
            <input
              id="duracao-real"
              className="field"
              type="number"
              min={1}
              max={300}
              value={duration}
              onChange={(event) => setDuration(event.target.value)}
            />
          </div>
          <fieldset>
            <legend className="field-label">Páginas que ficaram de fora</legend>
            <div className="mt-1 flex flex-wrap gap-x-4 gap-y-1">
              {pages.map((page) => (
                <label key={page.page_index} className="flex items-center gap-2 text-sm">
                  <input
                    type="checkbox"
                    className="h-5 w-5"
                    checked={notCovered.includes(page.page_index)}
                    onChange={(event) =>
                      setNotCovered((current) =>
                        event.target.checked
                          ? [...current, page.page_index]
                          : current.filter((item) => item !== page.page_index),
                      )
                    }
                  />
                  Página {page.page_index}
                </label>
              ))}
            </div>
          </fieldset>
        </div>
        <div className="mt-4">
          <label className="field-label" htmlFor="imprevisto">
            O que mudou em relação ao planejado
          </label>
          <textarea
            id="imprevisto"
            className="field min-h-20"
            value={unforeseen}
            onChange={(event) => setUnforeseen(event.target.value)}
          />
        </div>
      </section>

      {planAdaptations.length ? (
        <section aria-labelledby="adaptacoes-titulo">
          <h3 id="adaptacoes-titulo" className="font-display text-xl font-bold">
            Adaptações do plano
          </h3>
          <ul className="mt-3 space-y-3">
            {planAdaptations.map((adaptation) => {
              const entry = adaptations[adaptation.id];
              return (
                <li key={adaptation.id} className="surface space-y-2">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <p className="font-bold">{adaptation.action_title}</p>
                      <p className="muted">
                        Página {adaptation.page_index} · para{" "}
                        {adaptation.target_pseudonyms
                          .map((target) =>
                            /^turma$/i.test(target) ? "a turma toda" : studentName(target),
                          )
                          .join(", ")}
                      </p>
                    </div>
                    <select
                      className="field w-auto"
                      value={entry ? (entry.applied ? "applied" : "skipped") : ""}
                      onChange={(event) => {
                        const value = event.target.value;
                        if (!value) {
                          setAdaptations((current) => {
                            const next = { ...current };
                            delete next[adaptation.id];
                            return next;
                          });
                        } else {
                          setAdaptations((current) => ({
                            ...current,
                            [adaptation.id]: {
                              applied: value === "applied",
                              worked: "",
                              note: current[adaptation.id]?.note ?? "",
                            },
                          }));
                        }
                      }}
                    >
                      <option value="">Não registrar</option>
                      <option value="applied">Foi aplicada</option>
                      <option value="skipped">Não foi aplicada</option>
                    </select>
                  </div>
                  {entry?.applied ? (
                    <div className="grid gap-3 sm:grid-cols-2">
                      <div>
                        <label className="field-label" htmlFor={`funcionou-${adaptation.id}`}>
                          Funcionou?
                        </label>
                        <select
                          id={`funcionou-${adaptation.id}`}
                          className="field"
                          value={entry.worked}
                          onChange={(event) =>
                            setAdaptations((current) => ({
                              ...current,
                              [adaptation.id]: {
                                ...current[adaptation.id],
                                worked: event.target.value as Outcome | "",
                              },
                            }))
                          }
                        >
                          <option value="">Não informado</option>
                          <option value="YES">Sim</option>
                          <option value="PARTIALLY">Em parte</option>
                          <option value="NO">Não</option>
                        </select>
                      </div>
                      <div>
                        <label className="field-label" htmlFor={`nota-${adaptation.id}`}>
                          Observação
                        </label>
                        <input
                          id={`nota-${adaptation.id}`}
                          className="field"
                          value={entry.note}
                          onChange={(event) =>
                            setAdaptations((current) => ({
                              ...current,
                              [adaptation.id]: {
                                ...current[adaptation.id],
                                note: event.target.value,
                              },
                            }))
                          }
                        />
                      </div>
                    </div>
                  ) : null}
                </li>
              );
            })}
          </ul>
        </section>
      ) : null}

      <section aria-labelledby="participacao-novo-titulo">
        <h3 id="participacao-novo-titulo" className="font-display text-xl font-bold">
          Alunos acompanhados
        </h3>
        <ul className="mt-3 space-y-3">
          {students.map((student) => {
            const entry = participation[student.id];
            if (!entry) return null;
            return (
              <li key={student.id} className="surface space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <p className="font-bold">{studentName(student.pseudonym)}</p>
                  <label className="flex items-center gap-2 text-sm font-bold">
                    <input
                      type="checkbox"
                      className="h-5 w-5"
                      checked={entry.attended}
                      onChange={(event) =>
                        setParticipation((current) => ({
                          ...current,
                          [student.id]: { ...entry, attended: event.target.checked },
                        }))
                      }
                    />
                    Presente
                  </label>
                </div>
                <div className="grid gap-3 sm:grid-cols-3">
                  <div>
                    <label className="field-label" htmlFor={`part-${student.id}`}>
                      Participou
                    </label>
                    <select
                      id={`part-${student.id}`}
                      className="field"
                      value={entry.participated}
                      onChange={(event) =>
                        setParticipation((current) => ({
                          ...current,
                          [student.id]: {
                            ...entry,
                            participated: event.target.value as Outcome | "",
                          },
                        }))
                      }
                    >
                      <option value="">Não informado</option>
                      <option value="YES">Sim</option>
                      <option value="PARTIALLY">Em parte</option>
                      <option value="NO">Não</option>
                    </select>
                  </div>
                  <div>
                    <label className="field-label" htmlFor={`atividade-${student.id}`}>
                      Concluiu a atividade
                    </label>
                    <select
                      id={`atividade-${student.id}`}
                      className="field"
                      value={entry.completed}
                      onChange={(event) =>
                        setParticipation((current) => ({
                          ...current,
                          [student.id]: {
                            ...entry,
                            completed: event.target.value as Outcome | "",
                          },
                        }))
                      }
                    >
                      <option value="">Não informado</option>
                      <option value="YES">Sim</option>
                      <option value="PARTIALLY">Em parte</option>
                      <option value="NO">Não</option>
                    </select>
                  </div>
                  <div>
                    <label className="field-label" htmlFor={`apoio-${student.id}`}>
                      Precisou de apoio
                    </label>
                    <select
                      id={`apoio-${student.id}`}
                      className="field"
                      value={entry.neededSupport}
                      onChange={(event) =>
                        setParticipation((current) => ({
                          ...current,
                          [student.id]: {
                            ...entry,
                            neededSupport: event.target.value as "" | "yes" | "no",
                          },
                        }))
                      }
                    >
                      <option value="">Não informado</option>
                      <option value="yes">Sim</option>
                      <option value="no">Não</option>
                    </select>
                  </div>
                </div>
                <div>
                  <label className="field-label" htmlFor={`nota-${student.id}`}>
                    Observação
                  </label>
                  <input
                    id={`nota-${student.id}`}
                    className="field"
                    value={entry.note}
                    onChange={(event) =>
                      setParticipation((current) => ({
                        ...current,
                        [student.id]: { ...entry, note: event.target.value },
                      }))
                    }
                  />
                </div>
              </li>
            );
          })}
        </ul>
      </section>

      <div className="flex flex-wrap items-center gap-4 border-t border-line pt-5">
        <Button onClick={() => void submit()} disabled={!canSubmit} isLoading={submitting}>
          Salvar registro pós-aula
        </Button>
        {hasFreeText && !reviewed ? (
          <p className="text-sm text-ink-soft">
            Confira o relato e marque a conferência antes de salvar.
          </p>
        ) : null}
      </div>
    </div>
  );
}