"use client";

import { ArrowLeftRight, Pencil, Plus, Trash2 } from "lucide-react";
import { useMemo, useRef, useState } from "react";

import { ApiRequestError, deleteStudent, saveLayout } from "../../lib/api";
import { cn } from "../../lib/cn";
import { BARRIER_LABELS, roomShortName, studentName } from "../../lib/labels";
import {
  avatarOf,
  buildSeats,
  moveStudent,
  toRoomMap,
  withSeats,
  type RoomCanvas,
  type Seat,
} from "../../lib/room";
import { friendlyName } from "../../lib/studentNames";
import type {
  ClassroomContext,
  ClassroomLayout,
  Placement,
  StudentProfile,
} from "../../types/domain";
import { RoomScene } from "../room/RoomScene";
import { Button } from "../ui/Button";
import { useToast } from "../ui/Toast";
import { StudentForm } from "./StudentForm";

function Facts({ label, items }: { label: string; items: string[] }) {
  if (!items.length) return null;
  return (
    <>
      <dt className="font-bold text-board">{label}</dt>
      <dd>{items.join("; ")}</dd>
    </>
  );
}

/** Etapa 2: quem o professor acompanha de perto e onde cada um senta. */
export function StudentsTab({
  classroom,
  canvas,
  layout,
  placements,
  students,
  names,
  seatLabel,
  onRemember,
  onLayout,
  onStudents,
  onGoPlan,
  onGoSimulate,
  canSimulate,
}: {
  classroom: ClassroomContext;
  canvas: RoomCanvas;
  layout: ClassroomLayout | null;
  placements: Placement[];
  students: StudentProfile[];
  names: Record<string, string>;
  seatLabel: (student: StudentProfile) => string;
  onRemember: (id: string, name: string) => void;
  onLayout: (layout: ClassroomLayout) => void;
  onStudents: (students: StudentProfile[]) => void;
  onGoPlan: () => void;
  onGoSimulate: () => void;
  canSimulate: boolean;
}) {
  const { push } = useToast();
  const cards = useRef(new Map<string, HTMLLIElement>());
  const [selected, setSelected] = useState<string | null>(null);
  const [moving, setMoving] = useState(false);
  const [form, setForm] = useState<{ student: StudentProfile | null } | null>(null);
  const [removing, setRemoving] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const seats = useMemo(
    () => buildSeats(canvas.features, classroom.student_count, placements, students),
    [canvas.features, classroom.student_count, placements, students],
  );
  const seatOf = (id: string) => seats.find((seat) => seat.student?.id === id) ?? null;
  const chosen = students.find((student) => student.id === selected) ?? null;

  const persist = async (nextCanvas: RoomCanvas, nextPlacements: Placement[]) => {
    const saved = await saveLayout(
      classroom.id,
      toRoomMap(nextCanvas, nextPlacements, layout?.room_map ?? null),
    );
    onLayout(saved);
  };

  const fail = (cause: unknown, fallback: string) =>
    push(cause instanceof ApiRequestError ? cause.message : fallback, "danger");

  const pickSeat = async (seat: Seat) => {
    if (moving && chosen) {
      if (seat.student?.id === chosen.id) {
        setMoving(false);
        return;
      }
      setBusy(true);
      try {
        await persist(canvas, moveStudent(placements, chosen.id, seat.id));
        push(`${friendlyName(chosen, names)} mudou de lugar.`, "success");
      } catch (cause) {
        fail(cause, "Não foi possível mudar o lugar. Tente de novo.");
      } finally {
        setBusy(false);
        setMoving(false);
      }
      return;
    }
    if (!seat.student) return;
    setSelected(seat.student.id);
    cards.current.get(seat.student.id)?.scrollIntoView({ block: "nearest" });
  };

  const saved = async (student: StudentProfile, name: string, avatar: number) => {
    const exists = students.some((item) => item.id === student.id);
    const list = exists
      ? students.map((item) => (item.id === student.id ? student : item))
      : [...students, student];
    onRemember(student.id, name);
    onStudents(list);
    setForm(null);
    setSelected(student.id);
    try {
      await persist(
        { ...canvas, avatars: { ...canvas.avatars, [student.id]: avatar } },
        withSeats(canvas.features, placements, list),
      );
      push(
        exists
          ? `${friendlyName(student, { ...names, [student.id]: name })} foi atualizado.`
          : `${friendlyName(student, { ...names, [student.id]: name })} entrou na turma.`,
        "success",
      );
    } catch (cause) {
      fail(cause, "O aluno foi salvo, mas o lugar no mapa não. Tente mudar o lugar de novo.");
    }
  };

  const remove = async (student: StudentProfile) => {
    setBusy(true);
    try {
      await deleteStudent(student.id);
      onRemember(student.id, "");
      onStudents(students.filter((item) => item.id !== student.id));
      setSelected(null);
      push(`${studentName(student.pseudonym)} saiu da turma.`, "info");
    } catch (cause) {
      fail(cause, "Não foi possível remover o aluno. Tente de novo.");
    } finally {
      setBusy(false);
      setRemoving(null);
    }
  };

  return (
    <div className="grid gap-8 xl:grid-cols-[minmax(0,1.25fr)_minmax(0,1fr)]">
      <div className="xl:sticky xl:top-6 xl:self-start">
        <RoomScene
          features={canvas.features}
          seats={seats}
          avatar={(id) => avatarOf(id, canvas)}
          label={seatLabel}
          boardText={roomShortName(classroom.name)}
          selectedSeat={chosen ? (seatOf(chosen.id)?.id ?? null) : null}
          onSeat={(seat) => void pickSeat(seat)}
          seatHint={(seat) =>
            `Fileira ${seat.row}, carteira ${seat.col}: ${
              seat.student
                ? friendlyName(seat.student, names)
                : seat.classmate
                  ? "colega da turma"
                  : "livre"
            }`
          }
          description={`Mapa da sala com ${students.length} alunos acompanhados nas cadeiras vermelhas.`}
        />
        <p className="mt-2 text-sm text-ink-soft" aria-live="polite">
          {moving && chosen
            ? `Toque na carteira para onde ${friendlyName(chosen, names)} vai. Se houver outro aluno acompanhado nela, os dois trocam.`
            : "Toque em um aluno no mapa para ver o perfil dele ao lado."}
        </p>
      </div>

      <section aria-labelledby="alunos-titulo">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <h2 id="alunos-titulo" className="text-xl">
            Alunos acompanhados
          </h2>
          {classroom.is_preset ? null : (
            <Button
              onClick={() => setForm({ student: null })}
              icon={<Plus aria-hidden="true" className="h-5 w-5" />}
            >
              Cadastrar aluno
            </Button>
          )}
        </div>
        {classroom.is_preset ? (
          <p className="mt-2 text-sm text-ink-soft">
            Estes perfis são de demonstração e valem para as turmas de exemplo.
            Para cadastrar os seus alunos, crie uma turma.
          </p>
        ) : null}

        {students.length === 0 ? (
          <div className="mt-5 border-l-[3px] border-line-strong pl-4">
            <p className="max-w-measure">
              Nenhum aluno cadastrado nesta turma. Cadastre quem você acompanha
              de perto: o que já faz bem, onde trava e o que ajuda. É com esses
              perfis que a aula é testada.
            </p>
          </div>
        ) : (
          <ul className="mt-4 space-y-3">
            {students.map((student) => {
              const active = student.id === selected;
              const seat = seatOf(student.id);
              const gaps = student.gap_map;
              return (
                <li
                  key={student.id}
                  ref={(node) => {
                    if (node) cards.current.set(student.id, node);
                    else cards.current.delete(student.id);
                  }}
                  className={cn(
                    "rounded-card border bg-sheet p-4",
                    active ? "border-board shadow-[inset_4px_0_0_theme(colors.board.DEFAULT)]" : "border-line",
                  )}
                >
                  <div className="flex items-start gap-3">
                    <img
                      src={`/sala/aluno-${avatarOf(student.id, canvas)}.png`}
                      alt=""
                      className="h-12 w-12 shrink-0 object-contain"
                    />
                    <div className="min-w-0 flex-1">
                      <h3 className="text-lg leading-tight">
                        <button
                          type="button"
                          aria-pressed={active}
                          onClick={() => setSelected(active ? null : student.id)}
                          className="text-left font-bold underline-offset-4 hover:underline"
                        >
                          {friendlyName(student, names)}
                        </button>
                      </h3>
                      <p className="text-sm text-ink-soft">
                        {student.cognitive_profile}
                        {seat ? `, fileira ${seat.row}, carteira ${seat.col}` : ", sem lugar no mapa"}
                      </p>
                    </div>
                  </div>
                  <dl className="mt-3 grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-sm">
                    <Facts label="Já faz bem" items={gaps.mastered_skills} />
                    <Facts
                      label="Barreiras"
                      items={gaps.error_patterns.map(
                        (pattern) => `${pattern.topic} (${BARRIER_LABELS[pattern.barrier_type]})`,
                      )}
                    />
                    <Facts label="Apoios" items={gaps.recommended_scaffolding} />
                    <Facts label="Gatilhos" items={student.sensory_triggers} />
                  </dl>
                  <div className="mt-3 flex flex-wrap gap-2">
                    <Button
                      size="sm"
                      variant={moving && active ? "primary" : "secondary"}
                      disabled={busy}
                      onClick={() => {
                        setSelected(student.id);
                        setMoving(!(moving && active));
                      }}
                      icon={<ArrowLeftRight aria-hidden="true" className="h-4 w-4" />}
                    >
                      {moving && active ? "Cancelar a troca" : "Mudar de lugar"}
                    </Button>
                    {student.is_preset ? null : (
                      <>
                        <Button
                          size="sm"
                          variant="secondary"
                          onClick={() => setForm({ student })}
                          icon={<Pencil aria-hidden="true" className="h-4 w-4" />}
                        >
                          Editar
                        </Button>
                        {removing === student.id ? (
                          <>
                            <Button size="sm" variant="danger" isLoading={busy} onClick={() => void remove(student)}>
                              Confirmar a remoção
                            </Button>
                            <Button size="sm" variant="ghost" onClick={() => setRemoving(null)}>
                              Manter
                            </Button>
                          </>
                        ) : (
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={() => setRemoving(student.id)}
                            icon={<Trash2 aria-hidden="true" className="h-4 w-4" />}
                          >
                            Remover
                          </Button>
                        )}
                      </>
                    )}
                  </div>
                </li>
              );
            })}
          </ul>
        )}

        {students.length > 0 ? (
          <div className="mt-6 flex flex-wrap items-center gap-x-4 gap-y-2 border-t border-line pt-4">
            <Button size="lg" onClick={onGoPlan} disabled={!canSimulate}>
              Criar plano de aula
            </Button>
            <Button
              size="lg"
              variant="secondary"
              onClick={onGoSimulate}
              disabled={!canSimulate}
            >
              Ir para a avaliação
            </Button>
            {canSimulate ? null : (
              <p className="text-sm text-ink-soft">
                Falta revisar e salvar o contexto da sala.
              </p>
            )}
          </div>
        ) : null}
      </section>

      <StudentForm
        open={form !== null}
        classroomId={classroom.id}
        student={form?.student ?? null}
        knownName={form?.student ? (names[form.student.id] ?? "") : ""}
        avatar={
          form?.student
            ? avatarOf(form.student.id, canvas)
            : (students.length % 15) + 1
        }
        onClose={() => setForm(null)}
        onSaved={(student, name, avatar) => void saved(student, name, avatar)}
      />
    </div>
  );
}
