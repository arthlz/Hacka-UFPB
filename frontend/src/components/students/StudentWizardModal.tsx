"use client";

import {
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  FileText,
  RefreshCw,
  ShieldCheck,
  Upload,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";

import {
  ApiRequestError,
  createStudent,
  previewPrivacy,
  type PreviewPrivacyResponse,
  type StudentCreationResponse,
} from "../../lib/api";
import { cn } from "../../lib/cn";
import { DEMO_EXAM_PATH, DEMO_STUDENT } from "../../lib/demo";
import { studentName } from "../../lib/labels";
import type { StudentProfile } from "../../types/domain";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";
import { Modal } from "../ui/Modal";
import { GapMapCard } from "./GapMapCard";
import { PrivacyDiffViewer } from "./PrivacyDiffViewer";

const STEPS = ["Perfil", "Prova", "Privacidade", "Salvar"] as const;
const MAX_BYTES = 15 * 1024 * 1024;
const PROFILES = [
  "TEA Nível 1",
  "Dislexia",
  "TDAH combinado",
  "Defasagem em pré-requisitos básicos",
  "Outro",
];

function messageOf(error: unknown): string {
  if (error instanceof ApiRequestError) return error.message;
  return "Não deu certo desta vez. Tente de novo.";
}

function newKey(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) {
    return crypto.randomUUID();
  }
  return `${Date.now()}-${Math.random().toString(36).slice(2)}`;
}

export function StudentWizardModal({
  open,
  classroomId,
  onClose,
  onSaved,
}: {
  open: boolean;
  classroomId: string | null;
  onClose: () => void;
  onSaved: (student: StudentProfile) => void;
}) {
  const [step, setStep] = useState(0);
  const [profileChoice, setProfileChoice] = useState("");
  const [customProfile, setCustomProfile] = useState("");
  const [observations, setObservations] = useState("");
  const [triggersText, setTriggersText] = useState("");
  const [examFile, setExamFile] = useState<File | null>(null);
  const [preview, setPreview] = useState<PreviewPrivacyResponse | null>(null);
  const [reviewed, setReviewed] = useState(false);
  const [loadingPreview, setLoadingPreview] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [saved, setSaved] = useState<StudentCreationResponse | null>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  const idempotencyKey = useRef("");

  useEffect(() => {
    if (!open) return;
    setStep(0);
    setProfileChoice("");
    setCustomProfile("");
    setObservations("");
    setTriggersText("");
    setExamFile(null);
    setPreview(null);
    setReviewed(false);
    setError(null);
    setSaved(null);
    idempotencyKey.current = newKey();
  }, [open]);

  useEffect(() => {
    if (open) heading.current?.focus();
  }, [open, step]);

  const cognitiveProfile =
    profileChoice === "Outro" ? customProfile.trim() : profileChoice;
  const triggers = triggersText
    .split(/[,;\n]+/)
    .map((value) => value.trim())
    .filter(Boolean);

  const fillDemo = () => {
    setProfileChoice(DEMO_STUDENT.cognitiveProfile);
    setObservations(DEMO_STUDENT.observations);
    setTriggersText(DEMO_STUDENT.triggers.join(", "));
    setError(null);
  };

  const chooseExampleExam = async () => {
    setError(null);
    try {
      const response = await fetch(DEMO_EXAM_PATH);
      if (!response.ok) throw new Error("example");
      const blob = await response.blob();
      setExamFile(
        new File([blob], "prova-exemplo.pdf", { type: "application/pdf" }),
      );
    } catch {
      setError(
        "Não foi possível carregar a prova de exemplo. Envie um PDF do computador.",
      );
    }
  };

  const runPreview = async () => {
    if (!cognitiveProfile) {
      setError("Escolha o perfil do aluno antes de continuar.");
      return;
    }
    setLoadingPreview(true);
    setError(null);
    try {
      const response = await previewPrivacy({
        teacherObservations: observations,
        examFile,
      });
      setPreview(response);
      setReviewed(false);
      setStep(2);
    } catch (cause) {
      setError(messageOf(cause));
    } finally {
      setLoadingPreview(false);
    }
  };

  const save = async (forceReviewed = false) => {
    if (!classroomId) {
      setError("Escolha uma sala antes de salvar o aluno.");
      return;
    }
    if (!cognitiveProfile) {
      setError("Escolha o perfil do aluno antes de salvar.");
      return;
    }
    const mustReview = Boolean(preview?.privacy.requires_human_review);
    const confirmed = forceReviewed || reviewed;
    if (mustReview && !confirmed) {
      setError("Confira o texto e marque a caixa antes de salvar.");
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const response = await createStudent(
        {
          classroomId,
          cognitiveProfile,
          teacherObservations: observations,
          sensoryTriggers: triggers,
          examFile,
          reviewed: confirmed,
        },
        idempotencyKey.current,
      );
      setSaved(response);
      setStep(3);
      onSaved(response.student);
    } catch (cause) {
      if (
        cause instanceof ApiRequestError &&
        cause.code === "PRIVACY_REVIEW_REQUIRED"
      ) {
        setReviewed(false);
        setStep(2);
        setError(
          "Ainda pode haver um dado que identifica o aluno. Confira o texto e marque a caixa antes de salvar.",
        );
      } else {
        setError(messageOf(cause));
      }
    } finally {
      setSaving(false);
    }
  };

  const canContinueProfile = Boolean(cognitiveProfile);
  const mustReview = Boolean(preview?.privacy.requires_human_review);

  return (
    <Modal
      open={open}
      onClose={onClose}
      title="Adicionar aluno"
      description="Nome e documentos são retirados neste computador antes de qualquer IA ler o texto."
      footer={
        saved ? (
          <>
            <Button variant="secondary" onClick={onClose}>
              Fechar
            </Button>
            <Button
              onClick={() => {
                setStep(0);
                setSaved(null);
                setPreview(null);
                setExamFile(null);
                setObservations("");
                setReviewed(false);
                idempotencyKey.current = newKey();
              }}
            >
              Adicionar outro aluno
            </Button>
          </>
        ) : (
          <>
            <Button
              variant="secondary"
              onClick={() => {
                if (step === 0) onClose();
                else setStep((value) => value - 1);
              }}
              disabled={saving || loadingPreview}
              icon={<ArrowLeft aria-hidden="true" className="h-4 w-4" />}
            >
              {step === 0 ? "Cancelar" : "Voltar"}
            </Button>
            {step === 0 ? (
              <Button
                onClick={() => setStep(1)}
                disabled={!canContinueProfile}
                icon={<ArrowRight aria-hidden="true" className="h-4 w-4" />}
              >
                Escolher prova
              </Button>
            ) : null}
            {step === 1 ? (
              <Button
                onClick={() => void runPreview()}
                isLoading={loadingPreview}
                icon={<ShieldCheck aria-hidden="true" className="h-4 w-4" />}
              >
                Conferir privacidade
              </Button>
            ) : null}
            {step === 2 ? (
              <Button
                onClick={() => void save()}
                isLoading={saving}
                disabled={mustReview && !reviewed}
                icon={<CheckCircle2 aria-hidden="true" className="h-4 w-4" />}
              >
                Salvar aluno
              </Button>
            ) : null}
          </>
        )
      }
    >
      <div className="space-y-5">
        <ol className="flex flex-wrap gap-2" aria-label="Etapas do cadastro">
          {STEPS.map((label, index) => {
            const current = index === step;
            return (
              <li
                key={label}
                aria-current={current ? "step" : undefined}
                className={cn(
                  "rounded-badge border px-3 py-1 text-xs font-bold",
                  current
                    ? "border-board bg-board-tint text-board"
                    : index < step
                      ? "border-board-line bg-board-tint text-board"
                      : "border-line bg-paper text-ink-soft",
                )}
              >
                {index + 1}. {label}
              </li>
            );
          })}
        </ol>

        <h3 ref={heading} tabIndex={-1} className="text-lg outline-none">
          {step === 0
            ? "Perfil e observações"
            : step === 1
              ? "Prova anterior"
              : step === 2
                ? "Confira o que foi retirado"
                : "Aluno criado"}
        </h3>

        {error ? (
          <div
            role="alert"
            className="rounded-card border border-mark-line bg-mark-tint p-3 text-sm text-mark-deep"
          >
            <p className="font-bold">{error}</p>
            {error.includes("marque a caixa") ? (
              <div className="mt-2 flex flex-wrap gap-2">
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => {
                    setReviewed(true);
                    void save(true);
                  }}
                  isLoading={saving}
                >
                  Já conferi, salvar aluno
                </Button>
                <Button size="sm" variant="ghost" onClick={() => setStep(2)}>
                  Voltar à conferência
                </Button>
              </div>
            ) : null}
          </div>
        ) : null}

        {step === 0 ? (
          <div className="space-y-4">
            <div className="rounded-card border border-board-line bg-board-tint p-3">
              <p className="text-sm text-board">
                Quer só ver como funciona? Preencha com um aluno fictício.
              </p>
              <Button
                size="sm"
                variant="secondary"
                className="mt-2"
                onClick={fillDemo}
              >
                Usar exemplo fictício
              </Button>
            </div>
            <label className="block text-sm font-bold text-ink">
              Perfil do aluno
              <select
                value={profileChoice}
                onChange={(event) => setProfileChoice(event.target.value)}
                className="mt-1 min-h-11 w-full rounded-card border border-line-strong bg-sheet px-3 py-2 font-normal"
                required
              >
                <option value="">Selecione…</option>
                {PROFILES.map((profile) => (
                  <option key={profile} value={profile}>
                    {profile}
                  </option>
                ))}
              </select>
            </label>
            {profileChoice === "Outro" ? (
              <label className="block text-sm font-bold text-ink">
                Descreva o perfil
                <input
                  value={customProfile}
                  onChange={(event) => setCustomProfile(event.target.value)}
                  maxLength={300}
                  className="mt-1 min-h-11 w-full rounded-card border border-line-strong px-3 py-2 font-normal"
                  required
                />
              </label>
            ) : null}
            <label className="block text-sm font-bold text-ink">
              O que você observa em sala
              <textarea
                value={observations}
                onChange={(event) => setObservations(event.target.value)}
                maxLength={4000}
                rows={4}
                className="mt-1 w-full rounded-card border border-line-strong px-3 py-2 font-normal"
                aria-describedby="observacoes-ajuda"
              />
            </label>
            <p id="observacoes-ajuda" className="muted">
              Pode escrever o nome do aluno: ele é retirado antes de qualquer IA
              ler o texto.
            </p>
            <label className="block text-sm font-bold text-ink">
              Gatilhos sensoriais
              <input
                value={triggersText}
                onChange={(event) => setTriggersText(event.target.value)}
                className="mt-1 min-h-11 w-full rounded-card border border-line-strong px-3 py-2 font-normal"
                placeholder="ruído alto, excesso de texto por slide"
              />
            </label>
            <p className="muted">Separe os gatilhos por vírgula.</p>
          </div>
        ) : null}

        {step === 1 ? (
          <div className="space-y-4">
            <div className="rounded-card border border-dashed border-line-strong p-5 text-center">
              <Upload aria-hidden="true" className="mx-auto h-6 w-6 text-ink-faint" />
              <label className="mt-2 block text-sm font-bold text-ink">
                Envie a prova corrigida (PDF, PNG ou JPG, até 15 MB)
                <input
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg"
                  className="mt-3 block w-full text-sm"
                  onChange={(event) => {
                    const file = event.target.files?.[0] ?? null;
                    if (file && file.size > MAX_BYTES) {
                      setError("O arquivo passa de 15 MB. Envie uma versão menor.");
                      setExamFile(null);
                      return;
                    }
                    setError(null);
                    setExamFile(file);
                  }}
                />
              </label>
              {examFile ? (
                <p className="mt-3 flex items-center justify-center gap-2 text-sm font-bold text-board">
                  <FileText aria-hidden="true" className="h-4 w-4" />
                  {examFile.name} ({(examFile.size / 1024).toFixed(0)} KB)
                </p>
              ) : (
                <p className="muted mt-2">Opcional: sem prova, use só a observação.</p>
              )}
              <Button
                size="sm"
                variant="secondary"
                className="mt-3"
                onClick={() => void chooseExampleExam()}
              >
                Usar prova de exemplo (dados fictícios)
              </Button>
            </div>
            <p className="text-sm text-ink-soft">
              A prova é lida neste computador. O nome do arquivo e o cabeçalho
              com dados do aluno são descartados antes de qualquer IA.
            </p>
          </div>
        ) : null}

        {step === 2 && preview ? (
          <div className="space-y-4">
            <PrivacyDiffViewer
              privacy={preview.privacy}
              pages={preview.exam_preview.pages}
            />
            <div className="rounded-card border border-line p-4">
              <label className="flex items-start gap-2 text-sm font-bold text-ink">
                <input
                  type="checkbox"
                  checked={reviewed}
                  onChange={(event) => setReviewed(event.target.checked)}
                  className="mt-0.5 h-5 w-5 rounded border-line-strong"
                />
                <span>
                  Li o texto que a IA vai ler e não encontrei nenhum dado que
                  identifique o aluno.
                </span>
              </label>
              {mustReview ? (
                <p className="mt-2 text-sm text-hi-deep">
                  Encontramos algo que pode identificar o aluno. Só dá para salvar
                  depois que você conferir e marcar a caixa.
                </p>
              ) : (
                <p className="mt-2 text-sm text-ink-soft">
                  Não encontramos nada que identifique o aluno. Sua confirmação
                  fica registrada.
                </p>
              )}
            </div>
          </div>
        ) : null}

        {step === 3 && saved ? (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-2 rounded-card border border-board-line bg-board-tint p-3 text-sm text-board">
              <CheckCircle2 aria-hidden="true" className="h-5 w-5" />
              <span className="font-bold">
                {studentName(saved.student.pseudonym)} adicionado. O nome real ficou neste
                computador.
              </span>
              <Badge tone="success">
                {saved.privacy.requires_human_review
                  ? "Conferência registrada"
                  : "Nada a conferir"}
              </Badge>
            </div>
            <GapMapCard
              gapMap={saved.student.gap_map}
              pseudonym={saved.student.pseudonym}
            />
            <p className="text-xs text-ink-soft">
              Registro da conferência de privacidade: {saved.privacy.audit_id}
            </p>
          </div>
        ) : null}

        {loadingPreview ? (
          <p className="text-sm text-ink-soft" role="status" aria-live="polite">
            <RefreshCw aria-hidden="true" className="mr-1 inline h-4 w-4 animate-spin" />
            Retirando nomes e documentos…
          </p>
        ) : null}
      </div>
    </Modal>
  );
}
