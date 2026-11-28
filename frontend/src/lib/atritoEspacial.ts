import type { Grade, MapaEspacialSala, Pesos, Pos } from "./orquestracaoApi";

export function posIgual(a: Pos | null | undefined, b: Pos | null | undefined): boolean {
  return Boolean(a && b && a.col === b.col && a.fila === b.fila);
}

export function distanciaCadeiras(a: Pos, b: Pos): number {
  return Math.max(Math.abs(a.col - b.col), Math.abs(a.fila - b.fila));
}

export function calcularAtritoLocal(
  mapa: MapaEspacialSala,
  pos: Pos,
  pesos: Pesos,
  ancora: Pos | null | undefined,
): { atrito: number; faixa: "viavel" | "atencao" | "critico"; ancoraAdjacente: boolean } {
  const dq = mapa.dist_quadro[pos.fila]?.[pos.col] ?? 0;
  const ruido = mapa.exposicao_ruido[pos.fila]?.[pos.col] ?? 0;
  const adj = Boolean(ancora && distanciaCadeiras(pos, ancora) === 1);
  const bruto = dq * pesos.visao * 55 + ruido * pesos.sens_ruido * 55 - (adj ? 20 : 0);
  const atrito = Math.round(Math.min(100, Math.max(0, bruto)));
  const faixa = atrito <= 30 ? "viavel" : atrito <= 60 ? "atencao" : "critico";
  return { atrito, faixa, ancoraAdjacente: adj };
}

/** Ajusta a lista de células sem cadeira quando o professor muda `totalCadeiras` ou `grade`. */
export function reconciliarCadeirasCliente(
  totalCadeiras: number,
  grade: Grade,
  semCarteiraAtuais: Pos[],
  ocupadas: Pos[] = [],
): { grade: Grade; celulasBloqueadas: Pos[]; totalCadeiras: number } {
  let cols = Math.min(12, Math.max(2, grade.cols));
  let filas = Math.min(12, Math.max(2, grade.filas));
  const alvo = Math.max(1, Math.min(144, totalCadeiras));
  if (cols * filas < alvo) {
    const nec = Math.ceil(alvo / cols);
    if (nec <= 12) {
      filas = Math.max(2, nec);
    } else {
      filas = 12;
      cols = Math.min(12, Math.max(2, Math.ceil(alvo / filas)));
    }
  }
  const novaGrade = { cols, filas };
  const dentro = (p: Pos) => p.col >= 0 && p.col < cols && p.fila >= 0 && p.fila < filas;
  const bloqueadas: Pos[] = [];
  for (const p of semCarteiraAtuais) {
    if (
      dentro(p) &&
      !ocupadas.some((o) => posIgual(o, p)) &&
      !bloqueadas.some((b) => posIgual(b, p))
    ) {
      bloqueadas.push(p);
    }
  }
  let excesso = cols * filas - bloqueadas.length - alvo;
  if (excesso > 0) {
    for (let f = filas - 1; f >= 0 && excesso > 0; f--) {
      for (let c = cols - 1; c >= 0 && excesso > 0; c--) {
        const cand = { col: c, fila: f };
        if (
          !bloqueadas.some((b) => posIgual(b, cand)) &&
          !ocupadas.some((o) => posIgual(o, cand))
        ) {
          bloqueadas.push(cand);
          excesso--;
        }
      }
    }
  } else if (excesso < 0) {
    bloqueadas.splice(Math.max(0, bloqueadas.length + excesso));
  }
  return {
    grade: novaGrade,
    celulasBloqueadas: bloqueadas,
    totalCadeiras: cols * filas - bloqueadas.length,
  };
}
