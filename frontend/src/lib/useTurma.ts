"use client";

import { useCallback, useEffect, useMemo, useState } from "react";

import {
  ApiRequestError,
  fetchClassroom,
  fetchLayout,
  fetchStudents,
  type ClassroomConstraintsResponse,
} from "./api";
import { readCanvas, withSeats } from "./room";
import type { ClassroomLayout, StudentProfile } from "../types/domain";

/** A turma respondeu, mas o mapa ou os alunos não. */
class TurmaPartsError extends Error {
  constructor(readonly cause: unknown) {
    super("turma");
  }
}

/** Tudo o que uma turma guarda no servidor: sala, mapa e alunos acompanhados. */
export function useTurma(classroomId: string | null) {
  const [room, setRoom] = useState<ClassroomConstraintsResponse | null>(null);
  const [layout, setLayout] = useState<ClassroomLayout | null>(null);
  const [students, setStudents] = useState<StudentProfile[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [version, setVersion] = useState(0);

  useEffect(() => {
    let active = true;
    if (!classroomId) {
      setRoom(null);
      setLayout(null);
      setStudents([]);
      return undefined;
    }
    setLoading(true);
    setError(null);
    // A turma é buscada à parte: só o 404 dela quer dizer que a turma não existe.
    const mapAndStudents = Promise.all([fetchLayout(classroomId), fetchStudents(classroomId)]);
    mapAndStudents.catch(() => undefined);
    fetchClassroom(classroomId)
      .then(async (nextRoom) => {
        const [nextLayout, list] = await mapAndStudents.catch((cause) => {
          throw new TurmaPartsError(cause);
        });
        if (!active) return;
        setRoom(nextRoom);
        setLayout(nextLayout);
        // Nas turmas de exemplo valem os perfis compartilhados; nas do professor, só os dela.
        setStudents(
          list.items.filter((student) =>
            nextRoom.classroom.is_preset
              ? student.classroom_id === null || student.classroom_id === classroomId
              : student.classroom_id === classroomId,
          ),
        );
      })
      .catch((cause) => {
        if (!active) return;
        setRoom(null);
        const missing = (error: unknown) =>
          error instanceof ApiRequestError && error.status === 404;
        setError(
          cause instanceof TurmaPartsError
            ? missing(cause.cause)
              ? "A turma existe, mas o servidor está em uma versão anterior e não tem o mapa da sala. Reinicie a API e tente de novo."
              : "Não foi possível abrir o mapa e os alunos da turma. Confira a conexão e tente de novo."
            : missing(cause)
              ? "Esta turma não existe mais. Escolha outra na lista."
              : "Não foi possível abrir a turma. Confira a conexão e tente de novo.",
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [classroomId, version]);

  const classroom = room?.classroom ?? null;
  const ready = classroom?.id === classroomId;
  const canvas = useMemo(
    () => (classroom ? readCanvas(layout, classroom) : null),
    [classroom, layout],
  );
  const placements = useMemo(
    () =>
      canvas ? withSeats(canvas.features, layout?.room_map.placements ?? [], students) : [],
    [canvas, layout, students],
  );
  const reload = useCallback(() => setVersion((value) => value + 1), []);

  return {
    room: ready ? room : null,
    classroom: ready ? classroom : null,
    layout,
    canvas: ready ? canvas : null,
    placements,
    students: ready ? students : [],
    loading: loading || Boolean(classroomId && !ready && !error),
    error,
    setRoom,
    setLayout,
    setStudents,
    reload,
  };
}
