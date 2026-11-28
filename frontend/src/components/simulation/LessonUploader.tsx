"use client";

import { FileUp, Loader2, Sparkles } from "lucide-react";
import { useId, useState } from "react";

import { cn } from "../../lib/cn";
import type { LessonDocument } from "../../types/domain";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";

const MAX_BYTES = 15 * 1024 * 1024;

export function LessonUploader({
  lesson,
  uploading,
  exampleLoading,
  error,
  onUpload,
  onExample,
}: {
  lesson: LessonDocument | null;
  uploading: boolean;
  exampleLoading: boolean;
  error: string | null;
  onUpload: (file: File) => void;
  onExample: () => void;
}) {
  const inputId = useId();
  const [dragging, setDragging] = useState(false);
  const [localError, setLocalError] = useState<string | null>(null);

  const accept = (file: File | null) => {
    if (!file) return;
    if (file.type !== "application/pdf" && !file.name.toLowerCase().endsWith(".pdf")) {
      setLocalError("Envie um PDF nativo com texto selecionável.");
      return;
    }
    if (file.size > MAX_BYTES) {
      setLocalError("O PDF passa de 15 MB. Reduza o arquivo.");
      return;
    }
    setLocalError(null);
    onUpload(file);
  };

  const shownError = localError ?? error;

  return (
    <div className="space-y-4">
      <div
        className={cn(
          "rounded-card border-2 border-dashed p-5 text-center transition-colors",
          dragging
            ? "border-indigo-500 bg-indigo-50"
            : "border-slate-300 bg-slate-50",
        )}
        onDragOver={(event) => {
          event.preventDefault();
          setDragging(true);
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(event) => {
          event.preventDefault();
          setDragging(false);
          accept(event.dataTransfer.files?.[0] ?? null);
        }}
      >
        <FileUp aria-hidden="true" className="mx-auto h-7 w-7 text-slate-500" />
        <p className="mt-2 font-semibold text-slate-900">
          Arraste a aula em PDF ou escolha um arquivo
        </p>
        <p className="muted mt-1">PDF nativo, até 15 MB e 25 páginas.</p>
        <label
          htmlFor={inputId}
          className="mt-3 inline-flex min-h-11 cursor-pointer items-center justify-center rounded-card border border-slate-300 bg-white px-4 py-2 text-sm font-semibold text-slate-800 hover:border-indigo-400 hover:text-indigo-800"
        >
          Escolher PDF
        </label>
        <input
          id={inputId}
          type="file"
          accept=".pdf,application/pdf"
          className="sr-only"
          onChange={(event) => accept(event.target.files?.[0] ?? null)}
          disabled={uploading}
        />
        <div className="mt-3">
          <Button
            variant="secondary"
            size="sm"
            onClick={onExample}
            isLoading={exampleLoading}
            icon={<Sparkles aria-hidden="true" className="h-4 w-4" />}
          >
            Carregar aula exemplo (Matemática — 6 slides)
          </Button>
        </div>
      </div>

      {uploading ? (
        <p className="flex items-center gap-2 text-sm text-slate-700" role="status">
          <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" />
          Extraindo, sanitizando e conferindo páginas…
        </p>
      ) : null}

      {shownError ? (
        <p
          role="alert"
          className="rounded-card border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-950"
        >
          {shownError}
        </p>
      ) : null}

      {lesson ? (
        <div className="flex flex-wrap items-center gap-2 rounded-card border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-950">
          <span className="font-semibold">Material carregado:</span>
          <span>{lesson.filename}</span>
          <Badge tone="success">{lesson.total_pages} páginas</Badge>
          <Badge tone="info">{lesson.id}</Badge>
        </div>
      ) : null}
    </div>
  );
}
