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
  return "A operação falhou. Tente novamente.";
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
      setError("Escolha o perfil cognitivo antes de continuar.");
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
      setError("Escolha o perfil cognitivo antes de salvar.");
      return;
    }
    const mustReview = Boolean(preview?.privacy.requires_human_review);
    const confirmed = forceReviewed || reviewed;
    if (mustReview && !confirmed) {
      setError("Marque a revisão humana antes de enviar o texto para a IA.");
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
          "O backend pediu revisão humana: há risco residual no texto sanitizado. Revise o diff e confirme a revisão antes de enviar.",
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
      title="Adicionar aluno ao gêmeo digital"
      description="A prova e as observações são pseudonimizadas localmente antes de qualquer IA."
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
                Analisar privacidade
              </Button>
            ) : null}
            {step === 2 ? (
              <Button
                onClick={() => void save()}
                isLoading={saving}
                disabled={mustReview && !reviewed}
                icon={<CheckCircle2 aria-hidden="true" className="h-4 w-4" />}
              >
                Salvar aluno no gêmeo digital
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
                  "rounded-badge border px-3 py-1 text-xs font-semibold",
                  current
                    ? "border-indigo-600 bg-indigo-50 text-indigo-900"
                    : index < step
                      ? "border-emerald-200 bg-emerald-50 text-emerald-900"
                      : "border-slate-200 bg-slate-50 text-slate-600",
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
                ? "Confira o diff de privacidade"
                : "Aluno criado"}
        </h3>

        {error ? (
          <div
            role="alert"
            className="rounded-card border border-red-200 bg-red-50 p-3 text-sm text-red-950"
          >
            <p className="font-semibold">{error}</p>
            {error.includes("revisão humana") ? (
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
                  Marcar revisão e tentar de novo
                </Button>
                <Button size="sm" variant="ghost" onClick={() => setStep(2)}>
                  Voltar ao diff
                </Button>
              </div>
            ) : null}
          </div>
        ) : null}

        {step === 0 ? (
          <div className="space-y-4">
            <div className="rounded-card border border-indigo-200 bg-indigo-50 p-3">
              <p className="text-sm text-indigo-950">
                Para a demo, use a observação fictícia com PII de canário e veja
                o Privacy Gate trabalhar.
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
            <label className="block text-sm font-semibold text-slate-800">
              Perfil cognitivo
              <select
                value={profileChoice}
                onChange={(event) => setProfileChoice(event.target.value)}
                className="mt-1 min-h-11 w-full rounded-card border border-slate-300 bg-white px-3 py-2 font-normal"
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
              <label className="block text-sm font-semibold text-slate-800">
                Descreva o perfil
                <input
                  value={customProfile}
                  onChange={(event) => setCustomProfile(event.target.value)}
                  maxLength={300}
                  className="mt-1 min-h-11 w-full rounded-card border border-slate-300 px-3 py-2 font-normal"
                  required
                />
              </label>
            ) : null}
            <label className="block text-sm font-semibold text-slate-800">
              Observações do professor
              <textarea
                value={observations}
                onChange={(event) => setObservations(event.target.value)}
                maxLength={4000}
                rows={4}
                className="mt-1 w-full rounded-card border border-slate-300 px-3 py-2 font-normal"
                aria-describedby="observacoes-ajuda"
              />
            </label>
            <p id="observacoes-ajuda" className="muted">
              Texto livre é tratado como não confiável e passa pelo scrub antes de
              qualquer chamada de IA.
            </p>
            <label className="block text-sm font-semibold text-slate-800">
              Gatilhos sensoriais
              <input
                value={triggersText}
                onChange={(event) => setTriggersText(event.target.value)}
                className="mt-1 min-h-11 w-full rounded-card border border-slate-300 px-3 py-2 font-normal"
                placeholder="ruído alto, excesso de texto por slide"
              />
            </label>
            <p className="muted">Separe os gatilhos por vírgula.</p>
          </div>
        ) : null}

        {step === 1 ? (
          <div className="space-y-4">
            <div className="rounded-card border border-dashed border-slate-300 p-5 text-center">
              <Upload aria-hidden="true" className="mx-auto h-6 w-6 text-slate-500" />
              <label className="mt-2 block text-sm font-semibold text-slate-800">
                Envie a prova corrigida (PDF, PNG ou JPG, até 15 MB)
                <input
                  type="file"
                  accept=".pdf,.png,.jpg,.jpeg,application/pdf,image/png,image/jpeg"
                  className="mt-3 block w-full text-sm"
                  onChange={(event) => {
                    const file = event.target.files?.[0] ?? null;
                    if (file && file.size > MAX_BYTES) {
                      setError("O arquivo passa de 15 MB. Reduza o PDF.");
                      setExamFile(null);
                      return;
                    }
                    setError(null);
                    setExamFile(file);
                  }}
                />
              </label>
              {examFile ? (
                <p className="mt-3 flex items-center justify-center gap-2 text-sm font-semibold text-emerald-900">
                  <FileText aria-hidden="true" className="h-4 w-4" />
                  {examFile.name} · {(examFile.size / 1024).toFixed(0)} KB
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
                Usar prova de exemplo (com PII fictícia)
              </Button>
            </div>
            <p className="text-sm text-slate-700">
              A prova é extraída em memória. Nome do arquivo, metadados e
              cabeçalho identificável são descartados antes de qualquer IA.
            </p>
          </div>
        ) : null}

        {step === 2 && preview ? (
          <div className="space-y-4">
            <PrivacyDiffViewer
              privacy={preview.privacy}
              pages={preview.exam_preview.pages}
            />
            <div className="rounded-card border border-slate-200 p-4">
              <label className="flex items-start gap-2 text-sm font-semibold text-slate-900">
                <input
                  type="checkbox"
                  checked={reviewed}
                  onChange={(event) => setReviewed(event.target.checked)}
                  className="mt-0.5 h-5 w-5 rounded border-slate-300"
                />
                <span>
                  Revisei o texto sanitizado e confirmo que não há PII crua
                  visível.
                </span>
              </label>
              {mustReview ? (
                <p className="mt-2 text-sm text-amber-900">
                  A revisão é obrigatória porque o Privacy Gate encontrou risco
                  residual. O botão de salvar fica bloqueado até a confirmação.
                </p>
              ) : (
                <p className="mt-2 text-sm text-slate-600">
                  Sem risco residual alto. A confirmação ainda é registrada para
                  auditoria da demo.
                </p>
              )}
            </div>
          </div>
        ) : null}

        {step === 3 && saved ? (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-2 rounded-card border border-emerald-200 bg-emerald-50 p-3 text-sm text-emerald-950">
              <CheckCircle2 aria-hidden="true" className="h-5 w-5" />
              <span className="font-semibold">
                {saved.student.pseudonym} criado com privacidade local.
              </span>
              <Badge tone="success">
                {saved.privacy.requires_human_review
                  ? "Revisão registrada"
                  : "Sem revisão pendente"}
              </Badge>
            </div>
            <GapMapCard
              gapMap={saved.student.gap_map}
              pseudonym={saved.student.pseudonym}
            />
            <p className="text-xs text-slate-600">
              Audit: {saved.privacy.audit_id} · {saved.privacy.latency_ms.toFixed(1)} ms
            </p>
          </div>
        ) : null}

        {loadingPreview ? (
          <p className="text-sm text-slate-700" role="status" aria-live="polite">
            <RefreshCw aria-hidden="true" className="mr-1 inline h-4 w-4 animate-spin" />
            Rodando o Privacy Gate local…
          </p>
        ) : null}
      </div>
    </Modal>
  );
}
