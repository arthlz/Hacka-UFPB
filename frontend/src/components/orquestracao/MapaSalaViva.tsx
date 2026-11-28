"use client";

import { useState } from "react";

import { cn } from "../../lib/cn";
import { posIgual } from "../../lib/atritoEspacial";
import { codigoCurtoCadeira, nomeExibicaoAgente } from "../../lib/cofreNomes";
import {
  ESTRUTURA_ROTULOS,
  FAIXA_ROTULOS,
  NIVEL_ROTULOS,
  PAREDE_ROTULOS,
  type Estrutura,
  type FaixaAtrito,
  type MapaEspacialSala,
  type ParecerAluno,
  type Parede,
  type Pos,
  type Remanejamento,
  type SalaConfirmada,
  type VetorPercepcao,
} from "../../lib/orquestracaoApi";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";

function estruturasParede(estruturas: Estrutura[], parede: Parede): string {
  const itens = estruturas.filter((e) => e.parede === parede);
  if (!itens.length) return "";
  return itens
    .map((e) => {
      const base = ESTRUTURA_ROTULOS[e.tipo] ?? e.tipo;
      const ruido = e.ruido ? ` · ruído ${NIVEL_ROTULOS[e.ruido].toLowerCase()}` : "";
      return `${base}${ruido}`;
    })
    .join(" | ");
}

function classesFaixa(faixa: FaixaAtrito | undefined, selecionado: boolean): string {
  const anel = selecionado ? "ring-2 ring-pen ring-offset-2" : "";
  if (faixa === "critico") {
    return cn("border-2 border-mark bg-mark-tint text-mark-deep font-bold", anel);
  }
  if (faixa === "atencao") {
    return cn("border-2 border-hi-line bg-hi-tint text-hi-deep font-bold", anel);
  }
  if (faixa === "viavel") {
    return cn("border-2 border-board bg-board-tint text-board font-bold", anel);
  }
  return cn("border-2 border-pen bg-pen-tint text-pen font-bold", anel);
}

export function GradeEditorSala({
  sala,
  posicoesAlunos,
  nomesLocais,
  pincelAtivo,
  onClicarCelula,
}: {
  sala: SalaConfirmada;
  posicoesAlunos: Array<{ agenteId: string; posicao: Pos | null }>;
  nomesLocais: Record<string, string>;
  pincelAtivo: string;
  onClicarCelula: (pos: Pos) => void;
}) {
  const frente = estruturasParede(sala.estruturas, "frente") || PAREDE_ROTULOS.frente;
  const fundo = estruturasParede(sala.estruturas, "fundo");
  const esquerda = estruturasParede(sala.estruturas, "esquerda");
  const direita = estruturasParede(sala.estruturas, "direita");

  return (
    <div className="rounded-card border border-line bg-paper p-4">
      <div className="mb-3 rounded-control border border-board-line bg-board-tint px-3 py-1.5 text-center text-xs font-bold text-board">
        {frente} (fila 0)
      </div>

      <div className="flex items-stretch gap-2">
        {esquerda ? (
          <div className="flex w-8 shrink-0 items-center justify-center rounded-control border border-mark-line bg-mark-tint px-1 py-2 text-center text-xs font-bold text-mark-deep [writing-mode:vertical-rl]">
            {esquerda}
          </div>
        ) : null}

        <div
          className="grid flex-1 gap-2"
          style={{
            gridTemplateColumns: `repeat(${sala.grade.cols}, minmax(2.8rem, 1fr))`,
          }}
        >
          {Array.from({ length: sala.grade.filas }).map((_, fila) =>
            Array.from({ length: sala.grade.cols }).map((__, col) => {
              const p = { col, fila };
              const semCadeira = sala.celulas_bloqueadas.some((b) => posIgual(b, p));
              const ehAncora = posIgual(sala.ancora, p);
              const alunoAqui = posicoesAlunos.find((a) => posIgual(a.posicao, p));
              const rotulo = semCadeira
                ? "—"
                : ehAncora
                  ? "AN"
                  : alunoAqui
                    ? codigoCurtoCadeira(alunoAqui.agenteId)
                    : `${col},${fila}`;
              const descricaoAcessivel = semCadeira
                ? `Posição coluna ${col}, fila ${fila}: sem cadeira`
                : ehAncora
                  ? `Cadeira ${col},${fila}: colega-âncora`
                  : alunoAqui
                    ? `Cadeira ${col},${fila}: ${nomeExibicaoAgente(alunoAqui.agenteId, nomesLocais)}`
                    : `Cadeira livre ${col},${fila}`;

              return (
                <button
                  key={`${col}-${fila}`}
                  type="button"
                  onClick={() => onClicarCelula(p)}
                  aria-label={descricaoAcessivel}
                  title={`${descricaoAcessivel} — clique para aplicar "${pincelAtivo}"`}
                  className={cn(
                    "flex min-h-12 flex-col items-center justify-center rounded-control border px-1 py-1.5 text-xs transition-colors",
                    semCadeira
                      ? "border-dashed border-line bg-paper-dim text-ink-faint"
                      : ehAncora
                        ? "border-2 border-dashed border-pen bg-pen-tint font-bold text-pen"
                        : alunoAqui
                          ? "border-2 border-board bg-board-tint font-bold text-board"
                          : "border-line-strong bg-sheet text-ink-soft hover:border-board hover:text-ink",
                  )}
                >
                  <span>{rotulo}</span>
                  {!semCadeira && (ehAncora || alunoAqui) ? (
                    <span className="text-[0.68rem] font-normal opacity-80">
                      {col},{fila}
                    </span>
                  ) : null}
                </button>
              );
            }),
          )}
        </div>

        {direita ? (
          <div className="flex w-8 shrink-0 items-center justify-center rounded-control border border-hi-line bg-hi-tint px-1 py-2 text-center text-xs font-bold text-hi-deep [writing-mode:vertical-rl]">
            {direita}
          </div>
        ) : null}
      </div>

      {fundo ? (
        <div className="mt-3 rounded-control border border-hi-line bg-hi-tint px-3 py-1.5 text-center text-xs font-bold text-hi-deep">
          {fundo} (fundo)
        </div>
      ) : null}

      <div className="mt-3 flex flex-wrap gap-3 text-xs text-ink-soft">
        <span>
          <strong className="text-ink">{sala.total_cadeiras}</strong> cadeiras ativas
        </span>
        <span>
          <strong className="text-ink">{sala.celulas_bloqueadas.length}</strong> espaços sem cadeira (—)
        </span>
        <span>AN = Colega-âncora</span>
      </div>
    </div>
  );
}

export function ComparadorSalaViva({
  sala,
  mapa,
  remanejamento,
  pareceresAlunos,
  nomesLocais,
}: {
  sala: SalaConfirmada;
  mapa: MapaEspacialSala;
  remanejamento: Remanejamento;
  pareceresAlunos: ParecerAluno[];
  nomesLocais: Record<string, string>;
}) {
  const [modo, setModo] = useState<"antes" | "depois">("depois");
  const [mostrarMapaCampo, setMostrarMapaCampo] = useState(false);
  const idsAlunos = remanejamento.vetores_depois.map((v) => v.agente_id);
  const [selecionado, setSelecionado] = useState<string>(idsAlunos[0] ?? "ALUNO_01");

  const layout =
    modo === "antes" ? remanejamento.layout_antes : remanejamento.layout_depois;
  const vetores =
    modo === "antes" ? remanejamento.vetores_antes : remanejamento.vetores_depois;
  const vetorPorId = new Map<string, VetorPercepcao>(
    vetores.map((v) => [v.agente_id, v]),
  );
  const parecerPorId = new Map<string, ParecerAluno>(
    pareceresAlunos.map((p) => [p.agente_id, p]),
  );
  const movimentoPorId = new Map(remanejamento.aceitos.map((m) => [m.id, m]));

  const media =
    modo === "antes"
      ? remanejamento.atrito_medio_antes
      : remanejamento.atrito_medio_depois;
  const criticos =
    modo === "antes" ? remanejamento.criticos_antes : remanejamento.criticos_depois;

  const frente = estruturasParede(sala.estruturas, "frente") || "Quadro e professor (frente)";
  const fundo = estruturasParede(sala.estruturas, "fundo");
  const esquerda = estruturasParede(sala.estruturas, "esquerda");
  const direita = estruturasParede(sala.estruturas, "direita");

  const vetorSel = vetorPorId.get(selecionado);
  const parecerSel = parecerPorId.get(selecionado);
  const movSel = movimentoPorId.get(selecionado);

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="inline-flex rounded-control border border-line-strong bg-paper p-1">
          <Button
            size="sm"
            variant={modo === "antes" ? "primary" : "ghost"}
            onClick={() => setModo("antes")}
          >
            Layout original
          </Button>
          <Button
            size="sm"
            variant={modo === "depois" ? "primary" : "ghost"}
            onClick={() => setModo("depois")}
          >
            Proposta do Orquestrador-Juiz
          </Button>
        </div>

        <label className="flex cursor-pointer items-center gap-2 text-sm font-bold text-ink">
          <input
            type="checkbox"
            checked={mostrarMapaCampo}
            onChange={(e) => setMostrarMapaCampo(e.target.checked)}
            className="h-4 w-4"
          />
          Mostrar exposição a ruído e distância em cada cadeira
        </label>
      </div>

      <div className="grid gap-6 lg:grid-cols-[1.25fr_0.85fr]">
        <div className="surface space-y-3">
          <div className="rounded-control border border-board-line bg-board-tint px-3 py-1.5 text-center text-xs font-bold text-board">
            {frente} · {sala.total_cadeiras} cadeiras confirmadas
          </div>

          <div className="flex items-stretch gap-2">
            {esquerda ? (
              <div className="flex w-8 shrink-0 items-center justify-center rounded-control border border-mark-line bg-mark-tint px-1 py-2 text-center text-xs font-bold text-mark-deep [writing-mode:vertical-rl]">
                {esquerda}
              </div>
            ) : null}

            <div
              className="grid flex-1 gap-2"
              style={{
                gridTemplateColumns: `repeat(${sala.grade.cols}, minmax(3rem, 1fr))`,
              }}
            >
              {Array.from({ length: sala.grade.filas }).map((_, fila) =>
                Array.from({ length: sala.grade.cols }).map((__, col) => {
                  const p = { col, fila };
                  const semCadeira = sala.celulas_bloqueadas.some((b) => posIgual(b, p));
                  const ocupante = Object.entries(layout).find(([, pos]) =>
                    posIgual(pos, p),
                  )?.[0];
                  const ehAncora = ocupante === "ANCORA";
                  const v = ocupante && !ehAncora ? vetorPorId.get(ocupante) : undefined;
                  const ruidoCel = mapa.exposicao_ruido[fila]?.[col] ?? 0;
                  const distCel = mapa.dist_quadro[fila]?.[col] ?? 0;
                  const alertaCurto =
                    modo === "antes" && ocupante && !ehAncora
                      ? parecerPorId.get(ocupante)?.alertas[0]?.texto
                      : undefined;

                  return (
                    <button
                      key={`${col}-${fila}`}
                      type="button"
                      disabled={semCadeira || !ocupante || ehAncora}
                      onClick={() => {
                        if (ocupante && !ehAncora) setSelecionado(ocupante);
                      }}
                      title={
                        semCadeira
                          ? `Posição ${col},${fila}: sem cadeira`
                          : ocupante
                            ? `${nomeExibicaoAgente(ocupante, nomesLocais)} em (${col},${fila})`
                            : `Cadeira comum (${col},${fila}) · ruído ${ruidoCel.toFixed(2)}`
                      }
                      className={cn(
                        "relative flex min-h-14 flex-col items-center justify-center rounded-control border px-1 py-1.5 text-xs transition-all",
                        semCadeira
                          ? "cursor-default border-dashed border-line bg-paper-dim text-ink-faint"
                          : ehAncora
                            ? "cursor-default border-2 border-dashed border-pen bg-pen-tint font-bold text-pen"
                            : ocupante
                              ? classesFaixa(v?.faixa, selecionado === ocupante)
                              : mostrarMapaCampo && ruidoCel >= 0.6
                                ? "cursor-default border-mark-line bg-mark-tint text-mark-deep"
                                : mostrarMapaCampo && ruidoCel >= 0.25
                                  ? "cursor-default border-hi-line bg-hi-tint text-hi-deep"
                                  : "cursor-default border-line bg-paper text-ink-soft",
                      )}
                    >
                      <span>
                        {semCadeira
                          ? "—"
                          : ocupante
                            ? codigoCurtoCadeira(ocupante)
                            : `${col},${fila}`}
                      </span>
                      {!semCadeira && v ? (
                        <span className="text-[0.68rem] tabular-nums">atrito {v.atrito}</span>
                      ) : !semCadeira && mostrarMapaCampo ? (
                        <span className="text-[0.65rem] tabular-nums">
                          R:{ruidoCel.toFixed(1)} Q:{distCel.toFixed(1)}
                        </span>
                      ) : null}
                      {alertaCurto ? (
                        <span
                          aria-hidden="true"
                          className="mt-0.5 max-w-full truncate rounded-badge bg-sheet px-1 text-[0.62rem] font-normal text-ink"
                        >
                          {alertaCurto}
                        </span>
                      ) : null}
                    </button>
                  );
                }),
              )}
            </div>

            {direita ? (
              <div className="flex w-8 shrink-0 items-center justify-center rounded-control border border-hi-line bg-hi-tint px-1 py-2 text-center text-xs font-bold text-hi-deep [writing-mode:vertical-rl]">
                {direita}
              </div>
            ) : null}
          </div>

          {fundo ? (
            <div className="rounded-control border border-hi-line bg-hi-tint px-3 py-1.5 text-center text-xs font-bold text-hi-deep">
              {fundo} (fundo)
            </div>
          ) : null}

          <div className="flex flex-wrap items-center gap-3 pt-1 text-xs text-ink-soft">
            <Badge tone="success">Viável (0–30)</Badge>
            <Badge tone="warning">Atenção (31–60)</Badge>
            <Badge tone="danger">Crítico (&gt;60)</Badge>
            <Badge tone="info">AN = Colega-âncora</Badge>
            <span>Toque em um aluno (A1, A2…) para inspecionar.</span>
          </div>
        </div>

        <div className="space-y-4">
          <div className="surface space-y-2">
            <p className="text-sm font-bold text-ink-soft">Índice médio de atrito da sala</p>
            <div className="flex items-baseline justify-between gap-3">
              <p className="font-display text-3xl font-bold tabular-nums text-ink">{media}</p>
              <Badge
                tone={
                  criticos > 0 ? "danger" : media <= 30 ? "success" : "warning"
                }
              >
                {criticos > 0
                  ? `${criticos} ${criticos === 1 ? "barreira crítica ativa" : "barreiras críticas ativas"}`
                  : "Nenhuma barreira crítica ativa"}
              </Badge>
            </div>
            <p className="text-sm text-ink-soft">
              Comparativo: de <strong>{remanejamento.atrito_medio_antes}</strong> no layout
              original para <strong>{remanejamento.atrito_medio_depois}</strong> na proposta do
              Orquestrador-Juiz.
            </p>
          </div>

          {vetorSel ? (
            <div className="surface space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-lg">
                  {nomeExibicaoAgente(selecionado, nomesLocais)}
                </h3>
                <Badge
                  tone={
                    vetorSel.faixa === "critico"
                      ? "danger"
                      : vetorSel.faixa === "atencao"
                        ? "warning"
                        : "success"
                  }
                >
                  {FAIXA_ROTULOS[vetorSel.faixa]} · {vetorSel.atrito}
                </Badge>
              </div>

              <dl className="grid grid-cols-2 gap-x-4 gap-y-1.5 rounded-card border border-line bg-paper p-3 text-sm">
                <dt className="text-ink-soft">Cadeira na grade</dt>
                <dd className="text-right font-bold tabular-nums">
                  col {vetorSel.posicao.col}, fila {vetorSel.posicao.fila}
                </dd>
                <dt className="text-ink-soft">Distância do quadro</dt>
                <dd className="text-right tabular-nums">
                  {vetorSel.dist_quadro.toFixed(2)}
                </dd>
                <dt className="text-ink-soft">Exposição a ruído</dt>
                <dd className="text-right tabular-nums">
                  {vetorSel.exposicao_ruido.toFixed(2)}
                </dd>
                <dt className="text-ink-soft">Dupla com âncora</dt>
                <dd className="text-right font-bold">
                  {vetorSel.ancora_adjacente ? "Adjacente (−20)" : "Ausente (0)"}
                </dd>
              </dl>

              {modo === "antes" && parecerSel?.fala_espacial ? (
                <blockquote className="border-l-[3px] border-mark pl-3 text-sm italic text-ink">
                  “{parecerSel.fala_espacial}”
                </blockquote>
              ) : null}

              {modo === "depois" && movSel ? (
                <div className="space-y-2">
                  {movSel.fala_apos ? (
                    <blockquote className="border-l-[3px] border-board pl-3 text-sm italic text-ink">
                      “{movSel.fala_apos}”
                    </blockquote>
                  ) : null}
                  <p className="text-sm text-ink-soft">
                    <strong className="text-ink">Por que mudou:</strong> {movSel.motivo}
                  </p>
                </div>
              ) : null}
            </div>
          ) : null}

          <p className="text-xs text-ink-faint">{mapa.formula_atrito}</p>
        </div>
      </div>
    </div>
  );
}
