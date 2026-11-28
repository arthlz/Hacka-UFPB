import type {
  ClassroomContext,
  ClassroomLayout,
  Placement,
  RoomFeatures,
  RoomMap,
  StudentProfile,
} from "../types/domain";

// O mapa 2D da sala. O servidor guarda este objeto em `RoomMap.canvas` sem
// interpretar; a leitura aqui é tolerante para não quebrar com mapas antigos.

export const AVATAR_COUNT = 15;

export interface ReadingSummary {
  photo_count: number;
  findings: Array<{ field: string; basis: "PHOTO" | "DECLARED"; confidence: number }>;
}

export interface RoomCanvas {
  version: 1;
  features: RoomFeatures;
  /** O professor revisou e salvou o contexto da sala. */
  confirmed: boolean;
  /** Aparência de cada aluno acompanhado no mapa (1 a 15). */
  avatars: Record<string, number>;
  reading: ReadingSummary | null;
}

/** Fileiras e colunas que acomodam a turma. Mesmo cálculo de `room_reader.seat_grid`. */
export function seatGrid(count: number): { rows: number; cols: number } {
  const cols = Math.min(8, Math.max(2, Math.ceil(Math.sqrt((count * 4) / 3))));
  return { rows: Math.min(8, Math.ceil(count / cols)), cols };
}

export function defaultFeatures(classroom: ClassroomContext): RoomFeatures {
  return {
    ...seatGrid(classroom.student_count),
    board: classroom.available_resources.includes("whiteboard"),
    teacher_desk: true,
    door: "right",
    windows: "left",
    window_count: 2,
    floor: "wood",
    lighting: "even",
    glare: "none",
    outlets: true,
  };
}

const SIDES = ["left", "right", "none"];

function int(value: unknown, min: number, max: number, fallback: number): number {
  return typeof value === "number" && Number.isFinite(value)
    ? Math.min(max, Math.max(min, Math.round(value)))
    : fallback;
}

function pick<T extends string>(value: unknown, options: readonly string[], fallback: T): T {
  return typeof value === "string" && options.includes(value) ? (value as T) : fallback;
}

export function readCanvas(
  layout: ClassroomLayout | null,
  classroom: ClassroomContext,
): RoomCanvas {
  const raw = (layout?.room_map.canvas ?? {}) as Record<string, unknown>;
  const base = defaultFeatures(classroom);
  const f = (raw.features ?? {}) as Record<string, unknown>;
  const avatars: Record<string, number> = {};
  for (const [id, value] of Object.entries((raw.avatars ?? {}) as Record<string, unknown>)) {
    if (typeof value === "number") avatars[id] = int(value, 1, AVATAR_COUNT, 1);
  }
  const reading = raw.reading as ReadingSummary | undefined;
  return {
    version: 1,
    features: {
      rows: int(f.rows, 1, 8, base.rows),
      cols: int(f.cols, 1, 8, base.cols),
      board: typeof f.board === "boolean" ? f.board : base.board,
      teacher_desk: typeof f.teacher_desk === "boolean" ? f.teacher_desk : true,
      door: pick(f.door, SIDES, base.door),
      windows: pick(f.windows, SIDES, base.windows),
      window_count: int(f.window_count, 0, 4, base.window_count),
      floor: pick(f.floor, ["wood", "tile"], base.floor),
      lighting: pick(f.lighting, ["dim", "even", "bright"], base.lighting),
      glare: pick(f.glare, ["none", "board", "windows"], base.glare),
      outlets: typeof f.outlets === "boolean" ? f.outlets : true,
    },
    confirmed: raw.confirmed === true,
    avatars,
    reading:
      reading && typeof reading.photo_count === "number" && Array.isArray(reading.findings)
        ? reading
        : null,
  };
}

/** Corpo do PUT do mapa: preserva zonas e recursos que outra tela tenha gravado. */
export function toRoomMap(
  canvas: RoomCanvas,
  placements: Placement[],
  previous: RoomMap | null,
): RoomMap {
  return {
    zones: previous?.zones ?? [],
    resources: previous?.resources ?? [],
    placements,
    canvas: { ...(previous?.canvas ?? {}), ...canvas },
  };
}

export function seatId(row: number, col: number): string {
  return `f${row}c${col}`;
}

function parseSeat(seat: string | null): { row: number; col: number } | null {
  const match = seat?.match(/^f(\d+)c(\d+)$/);
  return match ? { row: Number(match[1]), col: Number(match[2]) } : null;
}

/** Aparência estável para quem ainda não escolheu: depende só do id do perfil. */
export function avatarOf(studentId: string, canvas: RoomCanvas): number {
  if (canvas.avatars[studentId]) return canvas.avatars[studentId];
  let hash = 0;
  for (const char of studentId) hash = (hash * 31 + char.charCodeAt(0)) >>> 0;
  return (hash % AVATAR_COUNT) + 1;
}

export interface Seat {
  id: string;
  row: number;
  col: number;
  /** Centro horizontal e base do assento, em % da cena. */
  x: number;
  y: number;
  /** Largura da cadeira, em % da largura da cena. */
  size: number;
  student: StudentProfile | null;
  /** Lugar de um colega da turma sem perfil cadastrado. */
  classmate: boolean;
}

// As carteiras ocupam a faixa abaixo da mesa do professor.
const FIELD = { left: 9, right: 91, top: 50, bottom: 97 };

/** Ordem em que os alunos acompanhados ganham lugar: da frente para o fundo, do centro para as pontas. */
function frontCenterFirst(rows: number, cols: number): Array<{ row: number; col: number }> {
  const center = (cols + 1) / 2;
  const order: Array<{ row: number; col: number }> = [];
  for (let row = 1; row <= rows; row += 1) {
    const line = Array.from({ length: cols }, (_, index) => index + 1).sort(
      (a, b) => Math.abs(a - center) - Math.abs(b - center) || a - b,
    );
    for (const col of line) order.push({ row, col });
  }
  return order;
}

/** Dá lugar a quem ainda não tem e devolve os posicionamentos completos. */
export function withSeats(
  features: RoomFeatures,
  placements: Placement[],
  students: StudentProfile[],
): Placement[] {
  const ids = new Set(students.map((student) => student.id));
  const taken = new Set<string>();
  const kept: Placement[] = [];
  for (const placement of placements) {
    const spot = parseSeat(placement.seat);
    const valid =
      ids.has(placement.student_id) &&
      spot !== null &&
      spot.row <= features.rows &&
      spot.col <= features.cols &&
      !taken.has(placement.seat as string);
    if (!valid) continue;
    taken.add(placement.seat as string);
    kept.push(placement);
  }
  const seated = new Set(kept.map((placement) => placement.student_id));
  const free = frontCenterFirst(features.rows, features.cols)
    .map((spot) => seatId(spot.row, spot.col))
    .filter((id) => !taken.has(id));
  for (const student of students) {
    if (seated.has(student.id)) continue;
    const seat = free.shift();
    if (!seat) break;
    kept.push({
      student_id: student.id,
      seat,
      zone_id: null,
      group: null,
      description: null,
    });
  }
  return kept;
}

/** Troca o aluno de lugar; se o destino tem outro aluno, os dois trocam. */
export function moveStudent(
  placements: Placement[],
  studentId: string,
  seat: string,
): Placement[] {
  const from = placements.find((item) => item.student_id === studentId)?.seat ?? null;
  return placements.map((item) => {
    if (item.student_id === studentId) return { ...item, seat };
    if (item.seat === seat) return { ...item, seat: from };
    return item;
  });
}

export function buildSeats(
  features: RoomFeatures,
  studentCount: number,
  placements: Placement[],
  students: StudentProfile[],
): Seat[] {
  const { rows, cols } = features;
  const byId = new Map(students.map((student) => [student.id, student]));
  const bySeat = new Map(
    placements
      .filter((placement) => placement.seat && byId.has(placement.student_id))
      .map((placement) => [placement.seat as string, byId.get(placement.student_id) ?? null]),
  );
  const pitchX = (FIELD.right - FIELD.left) / cols;
  const pitchY = (FIELD.bottom - FIELD.top) / rows;
  // A cena é 4:3: uma unidade de altura vale 0,75 de largura. O conjunto
  // cadeira + cabeça tem 1,8 da largura da cadeira e pode sobrepor um terço na fileira de trás.
  const size = Math.min(6.4, pitchX * 0.66, (pitchY * 0.75) / 1.22);
  const seats: Seat[] = [];
  // Colegas sem perfil preenchem as carteiras que sobram, na ordem de leitura.
  let classmates = Math.max(0, studentCount - bySeat.size);
  for (let row = 1; row <= rows; row += 1) {
    for (let col = 1; col <= cols; col += 1) {
      const id = seatId(row, col);
      const student = bySeat.get(id) ?? null;
      const classmate = !student && classmates > 0;
      if (classmate) classmates -= 1;
      seats.push({
        id,
        row,
        col,
        x: FIELD.left + pitchX * (col - 0.5),
        y: FIELD.top + pitchY * row,
        size,
        student,
        classmate,
      });
    }
  }
  return seats;
}

/** Onde alguém em pé fica ao atender um aluno: no corredor ao lado da carteira, do lado do centro. */
export function besideSeat(seat: Seat, seats: Seat[]): { x: number; y: number } {
  const neighbour = seats.find((item) => item.row === seat.row && item.col === seat.col + 1) ??
    seats.find((item) => item.row === seat.row && item.col === seat.col - 1);
  const aisle = neighbour ? Math.abs(neighbour.x - seat.x) / 2 : seat.size * 1.2;
  return { x: seat.x + (seat.x < 50 ? aisle : -aisle), y: seat.y - 0.5 };
}

export const FLOOR_LABELS: Record<RoomFeatures["floor"], string> = {
  wood: "Madeira ou taco",
  tile: "Piso frio (cerâmica ou cimento)",
};

export const LIGHTING_LABELS: Record<RoomFeatures["lighting"], string> = {
  dim: "Pouca luz",
  even: "Luz equilibrada",
  bright: "Muita claridade",
};

export const GLARE_LABELS: Record<RoomFeatures["glare"], string> = {
  none: "Sem reflexo",
  board: "Reflexo no quadro",
  windows: "Reflexo forte das janelas",
};

export const SIDE_LABELS: Record<RoomFeatures["door"], string> = {
  left: "À esquerda do quadro",
  right: "À direita do quadro",
  none: "Não aparece nesta parede",
};
