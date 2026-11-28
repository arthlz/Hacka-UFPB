"use client";

const STORAGE_KEY = "simulador.cofre_nomes.v1";

type MapaCofre = Record<string, Record<string, string>>;

function lerMapa(): MapaCofre {
  if (typeof window === "undefined") return {};
  try {
    const bruto = window.localStorage.getItem(STORAGE_KEY);
    return bruto ? (JSON.parse(bruto) as MapaCofre) : {};
  } catch {
    return {};
  }
}

export function salvarNomesTurma(turmaId: string, nomesPorAlias: Record<string, string>) {
  if (typeof window === "undefined") return;
  const atual = lerMapa();
  const limpo: Record<string, string> = {};
  for (const [alias, nome] of Object.entries(nomesPorAlias)) {
    const t = nome.trim();
    if (t) limpo[alias] = t;
  }
  atual[turmaId] = limpo;
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(atual));
  } catch {
    // Se o navegador bloquear localStorage, a tela segue exibindo "Aluno 1", "Aluno 2"...
  }
}

export function lerNomesTurma(turmaId: string | null | undefined): Record<string, string> {
  if (!turmaId) return {};
  return lerMapa()[turmaId] ?? {};
}

export function nomeExibicaoAgente(
  agenteId: string,
  nomesLocais: Record<string, string> = {},
): string {
  if (agenteId === "TURMA") return "Turma toda";
  if (agenteId === "ANCORA") return "Colega-âncora";
  if (agenteId === "ORQUESTRADOR") return "Orquestrador";
  if (agenteId === "JUIZ") return "Orquestrador-Juiz";
  if (agenteId === "PLANEJADOR") return "Planejador";
  if (agenteId === "GERADOR_SLIDES") return "Gerador de Slides";
  if (agenteId === "OTIMIZADOR") return "Ajuste espacial";
  if (agenteId === "RASCUNHO") return "Rascunho inicial";
  if (agenteId === "TODOS") return "Todos os agentes";
  if (agenteId === "PROFESSOR") return "Professor(a)";
  const local = nomesLocais[agenteId];
  const m = agenteId.match(/^ALUNO_0*(\d+)$/i);
  const rotuloPadrao = m ? `Aluno ${m[1]}` : agenteId;
  return local ? `${local} (${rotuloPadrao})` : rotuloPadrao;
}

export function codigoCurtoCadeira(agenteId: string): string {
  if (agenteId === "ANCORA") return "AN";
  const m = agenteId.match(/^ALUNO_0*(\d+)$/i);
  return m ? `A${m[1]}` : agenteId.slice(0, 3);
}
