import type { SimulationRecord } from "./api";
import { BARRIER_LABELS } from "./labels";
import { besideSeat, type Seat } from "./room";
import type { SimulationStreamState } from "./useSimulationStream";
import type { StudentProfile } from "../types/domain";

// Traduz o andamento real do teste (eventos SSE e resultado) no que a cena mostra.
// Tipos espelhados aqui para a cena não depender deste módulo.

type Tone = "reading" | "ok" | "doubt" | "stuck" | "overload" | "distracted";
type Pose = "seated" | "standing" | "sheet" | "marker";

export interface PageNote {
  studentId: string | null;
  tone: Tone | "class";
  /** O que o aluno diria ao ler a página, ou a observação sobre a turma. */
  text: string;
  why?: string;
}

export interface SceneState {
  teacher: { pose: Pose; x?: number; y?: number };
  bubbles: Record<string, { tone: Tone; label: string }>;
  boardText: string;
  /** Uma frase sobre o que está acontecendo, para a legenda e o leitor de tela. */
  caption: string;
  /** Durante o teste a IA só conhece os apelidos: a cena mostra o mesmo. */
  anonymous: boolean;
  notes: PageNote[];
}

const TONE_LABELS: Record<Tone, string> = {
  reading: "lendo a aula",
  ok: "acompanha",
  doubt: "tem dúvida",
  stuck: "travou",
  overload: "sobrecarga sensorial",
  distracted: "perdeu o foco",
};

export const TONE_LEGEND: Array<[Tone, string]> = [
  ["stuck", "Travou"],
  ["doubt", "Tem dúvida"],
  ["overload", "Sobrecarga sensorial"],
  ["distracted", "Perdeu o foco"],
  ["ok", "Acompanha"],
];

function bubble(tone: Tone) {
  return { tone, label: TONE_LABELS[tone] };
}

function toneOf(severity: string, category: string): Tone {
  if (severity === "OK") return "ok";
  if (category === "SENSORY_OVERLOAD") return "overload";
  if (category === "ATTENTION_REGULATION") return "distracted";
  return severity === "BLOCKER" ? "stuck" : "doubt";
}

const RISK_TONE: Record<string, Tone> = { HIGH: "stuck", MEDIUM: "doubt", LOW: "ok" };

export function sceneState({
  stream,
  simulation,
  page,
  students,
  seats,
  spots,
  idleText,
}: {
  stream: SimulationStreamState;
  simulation: SimulationRecord | null;
  page: number | null;
  students: StudentProfile[];
  seats: Seat[];
  spots: { board: { x: number; y: number }; front: { x: number; y: number } };
  idleText: string;
}): SceneState {
  const status = stream.status;
  const idle: SceneState = {
    teacher: { pose: "seated" },
    bubbles: {},
    boardText: idleText,
    caption: "A turma espera a aula começar.",
    anonymous: false,
    notes: [],
  };
  if (!status || status === "CANCELLED" || status === "FAILED") {
    return {
      ...idle,
      caption:
        status === "FAILED"
          ? "O teste parou antes de chegar ao plano."
          : status === "CANCELLED"
            ? "Teste cancelado."
            : idle.caption,
    };
  }

  if (status === "CREATED" || status === "ANONYMIZING") {
    return {
      ...idle,
      teacher: { pose: "sheet", ...spots.front },
      boardText: "Sem nomes",
      caption: "Nomes e documentos estão sendo retirados antes de qualquer leitura.",
      anonymous: true,
    };
  }

  if (status === "SIMULATING_PARALLEL" || status === "JUDGING_CONSTRAINTS") {
    const bubbles: SceneState["bubbles"] = {};
    for (const student of students) {
      const key = `student:${student.id}`;
      const progress = stream.agents[key];
      const done = stream.events.find(
        (event) => event.type === "AGENT_COMPLETED" && event.agent === key,
      );
      const risk = typeof done?.payload.risk === "string" ? done.payload.risk : null;
      if (progress?.status === "failed") continue;
      bubbles[student.id] = bubble(risk ? (RISK_TONE[risk] ?? "ok") : "reading");
    }
    const judging = status === "JUDGING_CONSTRAINTS";
    return {
      teacher: judging ? { pose: "marker", ...spots.board } : { pose: "sheet", ...spots.front },
      bubbles,
      boardText: judging ? "Conferindo o plano" : "Lendo a aula",
      caption: judging
        ? "As ideias de adaptação estão sendo conferidas com o que a sala tem."
        : "Cada aluno lê a aula página por página, ao mesmo tempo.",
      anonymous: true,
      notes: [],
    };
  }

  // COMPLETED: a aula página a página.
  const plan = simulation?.judge_output;
  if (!simulation || !plan || page === null) {
    return { ...idle, teacher: { pose: "standing", ...spots.board }, boardText: "Plano pronto" };
  }
  const bubbles: SceneState["bubbles"] = {};
  const notes: PageNote[] = [];
  for (const feedback of simulation.parallel_feedback?.students ?? []) {
    const point = feedback.friction_points.find((item) => item.page_index === page);
    const tone = point ? toneOf(point.severity, point.barrier_category) : "ok";
    bubbles[feedback.student_id] = bubble(tone);
    if (point && tone !== "ok") {
      notes.push({
        studentId: feedback.student_id,
        tone,
        text: point.internal_monologue_quote,
        why: BARRIER_LABELS[point.barrier_category],
      });
    }
  }
  for (const note of simulation.parallel_feedback?.class?.collective_bottlenecks ?? []) {
    const match = note.match(/^Página\s+(\d+):\s*(.+)$/i);
    if (match && Number(match[1]) === page) {
      notes.push({ studentId: null, tone: "class", text: match[2] });
    }
  }

  const pagePlan = plan.page_by_page_plan.find((item) => item.page_index === page);
  const adaptation =
    pagePlan?.micro_adaptations.find((item) => item.priority === "MUST") ??
    pagePlan?.micro_adaptations[0];
  let teacher: SceneState["teacher"] = { pose: "standing", ...spots.front };
  if (adaptation) {
    const target = simulation.students.find((student) =>
      adaptation.target_pseudonyms.includes(student.pseudonym),
    );
    const seat = target ? seats.find((item) => item.student?.id === target.id) : undefined;
    // O que se faz no quadro acontece no quadro; o resto, ao lado de quem precisa.
    if (adaptation.required_resources.includes("whiteboard")) {
      teacher = { pose: "marker", ...spots.board };
    } else if (seat) {
      teacher = {
        pose: adaptation.required_resources.includes("printed_handouts") ? "sheet" : "standing",
        ...besideSeat(seat, seats),
      };
    }
  }
  const stuck = notes.filter((note) => note.studentId).length;
  return {
    teacher,
    bubbles,
    boardText: `Página ${page}`,
    caption:
      stuck === 0
        ? `Página ${page}: os alunos acompanhados seguem a aula.`
        : `Página ${page}: ${stuck === 1 ? "1 aluno precisa" : `${stuck} alunos precisam`} de apoio.${
            adaptation ? ` O professor faz: ${adaptation.action_title.toLowerCase()}.` : ""
          }`,
    anonymous: false,
    notes,
  };
}
