"use client";

import { Check, EyeOff, Zap } from "lucide-react";
import type { CSSProperties, ReactNode } from "react";

import { cn } from "../../lib/cn";
import type { Seat } from "../../lib/room";
import type { RoomFeatures, StudentProfile } from "../../types/domain";

export type TeacherPose = "seated" | "standing" | "sheet" | "marker";
export type BubbleTone = "reading" | "ok" | "doubt" | "stuck" | "overload" | "distracted";

export interface SceneBubble {
  tone: BubbleTone;
  /** O que o leitor de tela anuncia junto do nome do aluno. */
  label: string;
}

export interface SceneTeacher {
  pose: TeacherPose;
  /** Onde ele fica em pé: centro horizontal e pés, em % da cena. */
  x?: number;
  y?: number;
}

const SPRITE = "/sala";
const TEACHER_SPRITES: Record<Exclude<TeacherPose, "seated">, string> = {
  standing: "professor-em-pe",
  sheet: "professor-atividade",
  marker: "professor-piloto",
};

const BUBBLE_STYLE: Record<BubbleTone, string> = {
  reading: "bg-sheet text-ink",
  ok: "bg-board-tint text-board",
  doubt: "bg-hi text-ink",
  distracted: "bg-hi text-ink",
  stuck: "bg-mark text-white",
  overload: "bg-mark text-white",
};

function BubbleGlyph({ tone }: { tone: BubbleTone }): ReactNode {
  if (tone === "reading") {
    return (
      <span className="room-dots" aria-hidden="true">
        <i />
        <i />
        <i />
      </span>
    );
  }
  if (tone === "ok") return <Check aria-hidden="true" className="h-[1em] w-[1em]" strokeWidth={3.5} />;
  if (tone === "overload") return <Zap aria-hidden="true" className="h-[1em] w-[1em]" strokeWidth={3} />;
  if (tone === "distracted") return <EyeOff aria-hidden="true" className="h-[1em] w-[1em]" strokeWidth={3} />;
  return <span aria-hidden="true">{tone === "doubt" ? "?" : "!"}</span>;
}

/** Onde ficam a mesa e o ponto de aula do professor para esta sala. */
export function teacherSpots(features: RoomFeatures) {
  const deskLeft = features.door !== "left";
  return {
    desk: { x: deskLeft ? 22 : 78, y: 44 },
    chair: { x: deskLeft ? 22 : 78, y: 38.5 },
    board: { x: deskLeft ? 69 : 31, y: 43 },
    front: { x: 50, y: 47 },
  };
}

function wallSlots(features: RoomFeatures) {
  const region = (side: "left" | "right") => {
    const door = features.door === side;
    const [from, to] = side === "left" ? [door ? 14.5 : 3, 34] : [66, door ? 85.5 : 97];
    return { from, to };
  };
  const windows: Array<{ x: number; width: number }> = [];
  if (features.windows !== "none" && features.window_count > 0) {
    const { from, to } = region(features.windows);
    const pitch = (to - from) / features.window_count;
    for (let index = 0; index < features.window_count; index += 1) {
      windows.push({ x: from + pitch * (index + 0.5), width: Math.min(6, pitch * 0.78) });
    }
  }
  return {
    windows,
    door: features.door === "none" ? null : features.door === "left" ? 8.5 : 91.5,
  };
}

/** Colegas sem perfil ganham uma figura fixa pela carteira, só para a sala parecer cheia. */
function classmateAvatar(seat: Seat): number {
  return ((seat.row * 7 + seat.col * 4) % 15) + 1;
}

function place(x: number, y: number, width: number, z?: number): CSSProperties {
  return {
    left: `${x}%`,
    top: `${y}%`,
    width: `${width}%`,
    zIndex: z ?? Math.round(y),
  };
}

/**
 * A sala vista do fundo: quadro na parede, mesa do professor à frente e as
 * fileiras de carteiras. Cadeira vermelha é aluno acompanhado; azul, colega da turma.
 */
export function RoomScene({
  features,
  seats,
  avatar,
  label,
  description,
  selectedSeat,
  onSeat,
  seatHint,
  teacher = { pose: "seated" },
  bubbles = {},
  boardText,
  className,
}: {
  features: RoomFeatures;
  seats: Seat[];
  avatar: (studentId: string) => number;
  /** Etiqueta curta sobre a cadeira do aluno acompanhado. */
  label: (student: StudentProfile) => string;
  /** Resumo em texto do que a cena mostra. */
  description: string;
  selectedSeat?: string | null;
  /** Com `onSeat`, as carteiras viram botões. */
  onSeat?: (seat: Seat) => void;
  seatHint?: (seat: Seat) => string;
  teacher?: SceneTeacher;
  bubbles?: Record<string, SceneBubble>;
  boardText?: string;
  className?: string;
}) {
  const spots = teacherSpots(features);
  const wall = wallSlots(features);
  const standing = teacher.pose !== "seated";
  const walker = standing
    ? { x: teacher.x ?? spots.board.x, y: teacher.y ?? spots.board.y }
    : { x: spots.chair.x + 8, y: spots.desk.y - 1 };
  const windowSide = features.windows === "right" ? "right" : "left";

  return (
    <figure className={cn("m-0", className)}>
      <div
        role="group"
        aria-label="Mapa da sala"
        className="room-scene relative aspect-[4/3] w-full select-none overflow-hidden rounded-card border-[3px] border-room-outline bg-room-floor"
        style={{
          backgroundImage: `url(${SPRITE}/${features.floor === "tile" ? "piso-ceramica" : "piso-madeira"}.webp)`,
          backgroundSize: "cover",
        }}
      >
        {/* Parede do fundo em duas cores, como a barra pintada das escolas. */}
        <div aria-hidden="true" className="absolute inset-x-0 top-0 h-[25.6%] border-b-[3px] border-room-outline bg-room-wall">
          <div className="absolute inset-x-0 bottom-0 h-[38%] border-t-2 border-room-outline/25 bg-room-band" />
        </div>

        {wall.windows.map((item) => (
          <img
            key={item.x}
            src={`${SPRITE}/janela.png`}
            alt=""
            className="room-sprite absolute -translate-x-1/2"
            style={{ left: `${item.x}%`, top: "3%", width: `${item.width}%`, zIndex: 1 }}
          />
        ))}
        {wall.door !== null ? (
          <img
            src={`${SPRITE}/porta.png`}
            alt=""
            className="room-sprite absolute -translate-x-1/2 -translate-y-full"
            style={place(wall.door, 25.6, 9, 1)}
          />
        ) : null}

        {features.board ? (
          <div className="absolute -translate-x-1/2 -translate-y-full" style={place(50, 29.5, 30, 2)}>
            <img src={`${SPRITE}/quadro.png`} alt="" className="room-sprite block w-full" />
            {boardText ? (
              <p
                aria-hidden="true"
                className="room-board-text absolute inset-x-[11%] top-[9%] flex h-[56%] items-center justify-center text-center font-display font-bold leading-tight text-room-outline"
              >
                <span className="line-clamp-2">{boardText}</span>
              </p>
            ) : null}
            {features.glare === "board" ? (
              <div
                aria-hidden="true"
                className="absolute inset-x-[8%] top-[6%] h-[62%]"
                style={{
                  background:
                    windowSide === "left"
                      ? "linear-gradient(105deg, rgba(255,255,255,.92) 8%, rgba(255,255,255,0) 58%)"
                      : "linear-gradient(255deg, rgba(255,255,255,.92) 8%, rgba(255,255,255,0) 58%)",
                }}
              />
            ) : null}
          </div>
        ) : null}

        {features.teacher_desk ? (
          <>
            <img
              src={`${SPRITE}/${standing ? "cadeira-professor" : "professor-sentado"}.png`}
              alt=""
              className="room-sprite absolute -translate-x-1/2 -translate-y-full"
              style={place(spots.chair.x, spots.chair.y, 8.5, 30)}
            />
            <img
              src={`${SPRITE}/mesa-professor.png`}
              alt=""
              className="room-sprite absolute -translate-x-1/2 -translate-y-full"
              style={place(spots.desk.x, spots.desk.y, 19, 31)}
            />
          </>
        ) : null}

        {/* O professor em pé fica montado o tempo todo para a caminhada ter de onde partir. */}
        <img
          src={`${SPRITE}/${TEACHER_SPRITES[standing ? (teacher.pose as Exclude<TeacherPose, "seated">) : "standing"]}.png`}
          alt=""
          className={cn(
            "room-sprite room-walker absolute -translate-x-1/2 -translate-y-full",
            standing || !features.teacher_desk ? "opacity-100" : "opacity-0",
          )}
          style={place(walker.x, walker.y, 5.6, Math.round(walker.y) + 1)}
        />

        {seats.map((seat) => {
          const student = seat.student;
          if (!student && !seat.classmate && !onSeat) return null;
          const bubble = student ? bubbles[student.id] : undefined;
          const selected = selectedSeat === seat.id;
          const body = (
            <>
              {selected ? (
                <span
                  aria-hidden="true"
                  className="absolute -bottom-[8%] left-1/2 h-[34%] w-[150%] -translate-x-1/2 rounded-[50%] border-2 border-room-outline bg-hi"
                />
              ) : null}
              {student || seat.classmate ? (
                <span className="relative z-[1] -mb-[52%] block aspect-[1/1.1] w-[105%]">
                  <img
                    src={`${SPRITE}/aluno-${student ? avatar(student.id) : classmateAvatar(seat)}.png`}
                    alt=""
                    className="room-sprite absolute inset-0 h-full w-full object-contain object-bottom"
                  />
                </span>
              ) : null}
              {student || seat.classmate ? (
                <img
                  src={`${SPRITE}/${student ? "cadeira-acompanhado" : "cadeira-turma"}.png`}
                  alt=""
                  className="room-sprite relative z-[2] block w-full"
                />
              ) : (
                <span className="relative block aspect-[1/1.1] w-full rounded-[18%] border-2 border-dashed border-room-outline/45 bg-white/25" />
              )}
              {student ? (
                <span className="room-tag absolute bottom-[36%] left-1/2 z-[3] max-w-[190%] -translate-x-1/2 truncate rounded-[3px] border border-room-outline bg-sheet px-[0.35em] font-bold leading-[1.35] text-ink">
                  {label(student)}
                </span>
              ) : null}
              {bubble ? (
                <span
                  key={bubble.tone}
                  className={cn(
                    "room-bubble absolute bottom-[104%] left-1/2 z-[4] flex -translate-x-1/2 items-center justify-center rounded-[5px] border-2 border-room-outline font-display font-bold",
                    BUBBLE_STYLE[bubble.tone],
                  )}
                >
                  <BubbleGlyph tone={bubble.tone} />
                  <span className="sr-only">{bubble.label}</span>
                </span>
              ) : null}
            </>
          );
          const shared = {
            className: cn(
              "absolute flex -translate-x-1/2 -translate-y-full flex-col items-center",
              bubble?.tone === "overload" && "room-shake",
              bubble?.tone === "reading" && "room-bob",
              onSeat && "cursor-pointer rounded-control",
            ),
            style: place(seat.x, seat.y, seat.size),
          };
          return onSeat ? (
            <button
              key={seat.id}
              type="button"
              aria-pressed={selected}
              aria-label={seatHint?.(seat) ?? `Fileira ${seat.row}, carteira ${seat.col}`}
              onClick={() => onSeat(seat)}
              {...shared}
            >
              {body}
            </button>
          ) : (
            <div key={seat.id} {...shared}>
              {body}
            </div>
          );
        })}

        {features.lighting === "dim" ? (
          <div aria-hidden="true" className="pointer-events-none absolute inset-0 z-[120] bg-room-outline/25" />
        ) : null}
        {features.glare === "windows" || features.lighting === "bright" ? (
          <div
            aria-hidden="true"
            className="pointer-events-none absolute inset-0 z-[120]"
            style={{
              background: `linear-gradient(${windowSide === "left" ? 112 : 248}deg, rgba(255,247,214,${features.glare === "windows" ? 0.62 : 0.3}) 0%, rgba(255,247,214,0) ${features.glare === "windows" ? 52 : 38}%)`,
            }}
          />
        ) : null}
      </div>
      <figcaption className="sr-only">{description}</figcaption>
    </figure>
  );
}
