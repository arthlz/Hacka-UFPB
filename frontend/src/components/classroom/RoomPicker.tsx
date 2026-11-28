"use client";

import { Check } from "lucide-react";

import { cn } from "../../lib/cn";
import { NOISE_LABELS, resourceList, roomShortName } from "../../lib/labels";
import type { ClassroomContext } from "../../types/domain";

/** Sala que abre selecionada no primeiro acesso: a mais restrita do seed. */
export const DEFAULT_ROOM_ID = "cls_restrita";

export function RoomPicker({
  classrooms,
  selectedId,
  onSelect,
  disabled = false,
}: {
  classrooms: ClassroomContext[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  disabled?: boolean;
}) {
  if (!classrooms.length) {
    return (
      <p className="notice notice-warn">
        Nenhuma sala cadastrada ainda. Recarregue a página; se continuar assim, o
        Simulador está sem os dados iniciais.
      </p>
    );
  }

  return (
    <div role="group" aria-label="Salas" className="grid gap-3 md:grid-cols-2">
      {classrooms.map((room) => {
        const selected = selectedId === room.id;
        return (
          <button
            key={room.id}
            type="button"
            aria-pressed={selected}
            disabled={disabled}
            onClick={() => onSelect(room.id)}
            className={cn(
              "flex cursor-pointer items-start gap-3 rounded-card border p-4 text-left transition-colors disabled:cursor-not-allowed disabled:opacity-60",
              selected
                ? "border-board bg-board-tint"
                : "border-line-strong bg-sheet hover:border-board",
            )}
          >
            <span
              aria-hidden="true"
              className={cn(
                "mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-badge border-2",
                selected ? "border-board bg-board text-white" : "border-line-strong",
              )}
            >
              {selected ? <Check className="h-4 w-4" strokeWidth={3} /> : null}
            </span>
            <span className="min-w-0">
              <span className="block font-bold text-ink">
                {roomShortName(room.name)}
              </span>
              <span className="mt-0.5 block text-sm text-ink-soft">
                {room.duration_minutes} min, {room.student_count} alunos, barulho{" "}
                {(NOISE_LABELS[room.noise_level] ?? room.noise_level).toLowerCase()}
              </span>
              <span className="block text-sm text-ink-soft">
                Tem {resourceList(room.available_resources)}
              </span>
            </span>
          </button>
        );
      })}
    </div>
  );
}
