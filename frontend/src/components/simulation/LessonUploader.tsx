"use client";

import { FileUp, Loader2 } from "lucide-react";
import { useId, useState } from "react";

import { cn } from "../../lib/cn";
import type { LessonDocument } from "../../types/domain";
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
      setLocalError(
        "Esse arquivo não é PDF. Exporte os slides ou o documento como PDF e envie de novo.",
      );
      return;
    }
    if (file.size > MAX_BYTES) {
      setLocalError("O PDF passa de 15 MB. Envie uma versão menor ou com menos imagens.");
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
          "rounded-card border-2 border-dashed p-6 transition-colors",
          dragging ? "border-board bg-board-tint" : "border-line-strong bg-paper",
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
        <p className="font-bold">
          {lesson
            ? "Trocar o material: arraste outro PDF para cá"
            : "Arraste o PDF da aula para cá"}
        </p>
        <p className="muted mt-1">
          Slides ou apostila em PDF com texto selecionável, até 15 MB e 25 páginas.
        </p>
        <div className="mt-4 flex flex-wrap items-center gap-3">
          <label
            htmlFor={inputId}
            className="inline-flex min-h-11 cursor-pointer items-center justify-center gap-2 rounded-control bg-board px-4 py-2 font-bold text-white hover:bg-board-deep has-[:focus-visible]:outline has-[:focus-visible]:outline-[3px] has-[:focus-visible]:outline-offset-2 has-[:focus-visible]:outline-pen"
          >
            <FileUp aria-hidden="true" className="h-5 w-5" />
            Escolher PDF
            <input
              id={inputId}
              type="file"
              accept=".pdf,application/pdf"
              className="sr-only"
              onChange={(event) => accept(event.target.files?.[0] ?? null)}
              disabled={uploading}
            />
          </label>
          <Button variant="secondary" onClick={onExample} isLoading={exampleLoading}>
            Usar a aula de exemplo
          </Button>
        </div>
        <p className="muted mt-3">
          A aula de exemplo é de Matemática do 8º ano: equações do primeiro grau, 6
          páginas.
        </p>
      </div>

      {uploading ? (
        <p className="flex items-center gap-2 text-sm" role="status">
          <Loader2 aria-hidden="true" className="h-4 w-4 animate-spin" />
          Lendo as páginas e retirando nomes e documentos…
        </p>
      ) : null}

      {shownError ? (
        <p role="alert" className="notice notice-error">
          {shownError}
        </p>
      ) : null}
    </div>
  );
}
