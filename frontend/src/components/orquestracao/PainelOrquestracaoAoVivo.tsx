"use client";

import {
  AlertTriangle,
  Check,
  Download,
  Loader2,
  Presentation,
  Printer,
} from "lucide-react";
import { useState } from "react";

import { downloadText } from "../../lib/api";
import { cn } from "../../lib/cn";
import { nomeExibicaoAgente } from "../../lib/cofreNomes";
import {
  baixarPlanoMarkdown,
  baixarSlidesMarkdown,
  LAYOUT_SLIDE_ROTULOS,
  RECURSO_ORQ_ROTULOS,
  type AulaOrquestrada,
  type ParecerAluno,
  type ParecerTurma,
  type StatusAulaOrq,
  type TurmaOrquestrada,
} from "../../lib/orquestracaoApi";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";
import { Tabs, type TabItem } from "../ui/Tabs";
import { ComparadorSalaViva } from "./MapaSalaViva";

const ETAPAS_BARRA: Array<{ id: StatusAulaOrq; rotulo: string }> = [
  { id: "PLANEJANDO_RASCUNHO", rotulo: "1. Planejador (rascunho)" },
  { id: "RODADA_1_PARECERES", rotulo: "2. Agentes em paralelo (R1)" },
  { id: "RODADA_2_MURAL", rotulo: "3. Mural entre agentes (R2)" },
  { id: "ORQUESTRADOR_JUIZ", rotulo: "4. Orquestrador-Juiz + Sala" },
  { id: "GERANDO_SLIDES_BASE", rotulo: "5. Documento base de slides" },
];

function indiceStatus(s: StatusAulaOrq): number {
  if (s === "PLANEJANDO_RASCUNHO") return 0;
  if (s === "RODADA_1_PARECERES") return 1;
  if (s === "RODADA_2_MURAL") return 2;
  if (s === "ORQUESTRADOR_JUIZ") return 3;
  if (s === "GERANDO_SLIDES_BASE") return 4;
  if (s === "CONCLUIDA") return 5;
  return -1;
}

function duracao(ms: number | undefined): string {
  if (!ms) return "—";
  return ms >= 1000 ? `${(ms / 1000).toFixed(1)} s` : `${Math.round(ms)} ms`;
}

export function PainelOrquestracaoAoVivo({
  turma,
  aula,
  conectado,
  nomesLocais,
}: {
  turma: TurmaOrquestrada;
  aula: AulaOrquestrada;
  conectado: boolean;
  nomesLocais: Record<string, string>;
}) {
  const [aba, setAba] = useState("dialogo");
  const [baixandoPlano, setBaixandoPlano] = useState(false);
  const [baixandoSlides, setBaixandoSlides] = useState(false);

  const atual = indiceStatus(aula.status);
  const pareceresAlunos = aula.pareceres.filter(
    (p): p is ParecerAluno => p.tipo === "aluno",
  );
  const parecerTurma = aula.pareceres.find(
    (p): p is ParecerTurma => p.tipo === "turma",
  );

  const handleBaixarPlano = async () => {
    setBaixandoPlano(true);
    try {
      const md = await baixarPlanoMarkdown(aula.id);
      downloadText(`plano-dua-${aula.id}.md`, md, "text/markdown;charset=utf-8");
    } finally {
      setBaixandoPlano(false);
    }
  };

  const handleBaixarSlides = async () => {
    setBaixandoSlides(true);
    try {
      const md = await baixarSlidesMarkdown(aula.id);
      downloadText(
        `documento-base-slides-${aula.id}.md`,
        md,
        "text/markdown;charset=utf-8",
      );
    } finally {
      setBaixandoSlides(false);
    }
  };

  const abas: TabItem[] = [
    {
      id: "dialogo",
      label: `Comunicação dos agentes (${aula.pareceres.length})`,
      content: (
        <div className="space-y-8">
          {aula.rascunho ? (
            <section className="surface space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-lg">
                  Rascunho inicial do Planejador (o que os agentes analisaram)
                </h3>
                {aula.habilidades_bncc.length ? (
                  <Badge tone="info">BNCC: {aula.habilidades_bncc.join(", ")}</Badge>
                ) : null}
              </div>
              {aula.habilidades_detalhe.length ? (
                <ul className="space-y-1 rounded-card border border-pen-line bg-pen-tint p-3">
                  {aula.habilidades_detalhe.map((h) => (
                    <li key={h.codigo} className="text-xs text-pen">
                      <strong>{h.codigo}</strong> · {h.objeto}: {h.para_o_professor}
                    </li>
                  ))}
                </ul>
              ) : null}
              <p className="text-sm text-ink-soft">{aula.rascunho.objetivo}</p>
              <div className="grid gap-3 md:grid-cols-2">
                {aula.rascunho.etapas.map((et) => (
                  <div
                    key={et.etapa_id}
                    className="rounded-card border border-line bg-paper p-3 text-sm"
                  >
                    <p className="font-bold">
                      {et.etapa_id.toUpperCase()} · {et.titulo} ({et.minutos} min)
                    </p>
                    <p className="mt-1 text-ink-soft">{et.descricao}</p>
                    <p className="mt-2 border-l-2 border-board pl-2 text-xs text-ink">
                      <strong>Material literal:</strong> {et.material}
                    </p>
                  </div>
                ))}
              </div>
            </section>
          ) : null}

          {aula.pareceres.length ? (
            <section className="space-y-4">
              <h3 className="text-lg">
                Rodada 1 — Pareceres em paralelo (agentes dos alunos + Agente Turma)
              </h3>
              <div className="grid gap-4 lg:grid-cols-2">
                {parecerTurma ? (
                  <article className="surface space-y-3 border-l-4 border-pen">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h4 className="text-base">
                        Agente Turma ({aula.restricoes.alunos_sem_especificidade} alunos gerais)
                      </h4>
                      <Badge
                        tone={
                          parecerTurma.minutos_estimados > aula.restricoes.duracao_min
                            ? "warning"
                            : "info"
                        }
                      >
                        Estima {parecerTurma.minutos_estimados} min reais
                      </Badge>
                    </div>
                    {parecerTurma.riscos_de_ritmo.length ? (
                      <ul className="list-disc space-y-1 pl-5 text-sm text-ink-soft">
                        {parecerTurma.riscos_de_ritmo.map((r) => (
                          <li key={r}>{r}</li>
                        ))}
                      </ul>
                    ) : null}
                    <div className="space-y-2">
                      {parecerTurma.pontos_de_atrito.map((pt, idx) => (
                        <div
                          key={`${pt.etapa_id}-${idx}`}
                          className="rounded-control border border-line bg-paper p-2.5 text-xs"
                        >
                          <span className="font-bold">{pt.etapa_id.toUpperCase()}:</span>{" "}
                          “{pt.trecho_exato}” → {pt.motivo}
                        </div>
                      ))}
                    </div>
                    <p className="text-sm">
                      <strong>Pedido coletivo:</strong> {parecerTurma.pedido}
                    </p>
                  </article>
                ) : null}

                {pareceresAlunos.map((p) => (
                  <article key={p.agente_id} className="surface space-y-3 border-l-4 border-board">
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h4 className="text-base">
                        {nomeExibicaoAgente(p.agente_id, nomesLocais)}
                      </h4>
                      <div className="flex flex-wrap gap-1.5">
                        {p.alertas.map((al) => (
                          <Badge key={al.texto} tone="warning">
                            {al.texto}
                          </Badge>
                        ))}
                      </div>
                    </div>
                    <p className="text-xs text-ink-soft">
                      <strong>Lacuna mobilizada:</strong> {p.lacuna_mobilizada}
                    </p>
                    <blockquote className="border-l-2 border-mark pl-2.5 text-xs italic text-ink">
                      “{p.fala_espacial}”
                    </blockquote>
                    <div className="space-y-2">
                      {p.pontos_de_atrito.map((pt, idx) => (
                        <div
                          key={`${pt.etapa_id}-${idx}`}
                          className="rounded-control border border-line bg-paper p-2.5 text-xs"
                        >
                          <span className="font-bold">{pt.etapa_id.toUpperCase()}:</span>{" "}
                          “{pt.trecho_exato}” → {pt.motivo}
                        </div>
                      ))}
                    </div>
                    <p className="text-sm">
                      <strong>Pedido ao professor:</strong> {p.pedido}
                    </p>
                  </article>
                ))}
              </div>
            </section>
          ) : null}

          {aula.replicas.length ? (
            <section className="surface space-y-4">
              <div>
                <h3 className="text-lg">
                  Rodada 2 — Mural de comunicação direta entre os agentes
                </h3>
                <p className="muted mt-1">
                  Cada agente leu no mural o pedido dos demais colegas e da turma e declarou se apoia, complementa ou entra em conflito.
                </p>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full border-collapse text-left text-sm">
                  <thead>
                    <tr className="border-b-2 border-line-strong">
                      <th className="py-2 pr-3 font-bold">Quem reage ↓ \ Pedido de →</th>
                      {aula.replicas.map((r) => (
                        <th key={r.agente_id} className="py-2 px-2 font-bold">
                          {nomeExibicaoAgente(r.agente_id, nomesLocais)}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {aula.replicas.map((linha) => {
                      const mapaPos = new Map(
                        linha.reacoes.map((x) => [x.para, x.posicao]),
                      );
                      return (
                        <tr key={linha.agente_id} className="border-b border-line">
                          <th scope="row" className="py-2 pr-3 font-bold">
                            {nomeExibicaoAgente(linha.agente_id, nomesLocais)}
                          </th>
                          {aula.replicas.map((col) => {
                            if (col.agente_id === linha.agente_id) {
                              return (
                                <td key={col.agente_id} className="py-2 px-2 text-ink-faint">
                                  —
                                </td>
                              );
                            }
                            const pos = mapaPos.get(col.agente_id);
                            return (
                              <td key={col.agente_id} className="py-2 px-2">
                                <Badge
                                  tone={
                                    pos === "conflita"
                                      ? "danger"
                                      : pos === "complementa"
                                        ? "info"
                                        : "success"
                                  }
                                >
                                  {pos ?? "—"}
                                </Badge>
                              </td>
                            );
                          })}
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              <div className="grid gap-3 md:grid-cols-2">
                {aula.replicas.flatMap((rep) =>
                  rep.reacoes
                    .filter((x) => x.posicao === "conflita")
                    .map((x) => (
                      <div
                        key={`${rep.agente_id}-${x.para}`}
                        className="rounded-card border border-mark-line bg-mark-tint p-3 text-sm text-mark-deep"
                      >
                        <p className="font-bold">
                          Conflito: {nomeExibicaoAgente(rep.agente_id, nomesLocais)} ×{" "}
                          {nomeExibicaoAgente(x.para, nomesLocais)}
                        </p>
                        <p className="mt-1 text-ink">{x.motivo}</p>
                        {x.proposta ? (
                          <p className="mt-1 text-xs text-ink-soft">
                            <strong>Proposta de conciliação:</strong> {x.proposta}
                          </p>
                        ) : null}
                      </div>
                    )),
                )}
              </div>

              {aula.juiz?.conflitos_resolvidos.length ? (
                <div className="space-y-2 border-t border-line pt-3">
                  <p className="text-sm font-bold text-board">
                    Como o Orquestrador-Juiz arbitrou os conflitos:
                  </p>
                  {aula.juiz.conflitos_resolvidos.map((c, idx) => (
                    <div
                      key={`${c.tema}-${idx}`}
                      className="rounded-card border border-board-line bg-board-tint p-3 text-sm"
                    >
                      <p className="font-bold text-board">
                        {c.agentes
                          .map((ag) => nomeExibicaoAgente(ag, nomesLocais))
                          .join(" × ")}{" "}
                        — {c.tema}
                      </p>
                      <p className="mt-1 text-ink">{c.decisao}</p>
                      <p className="mt-0.5 text-xs text-ink-soft">{c.motivo}</p>
                    </div>
                  ))}
                </div>
              ) : null}
            </section>
          ) : null}
        </div>
      ),
    },
    {
      id: "sala",
      label: "Sala e assentos (Original × Juiz)",
      content: aula.remanejamento ? (
        <ComparadorSalaViva
          sala={turma.sala}
          mapa={turma.mapa_espacial}
          remanejamento={aula.remanejamento}
          pareceresAlunos={pareceresAlunos}
          nomesLocais={nomesLocais}
        />
      ) : (
        <p className="surface text-sm text-ink-soft">
          O comparativo espacial entre o layout original e a proposta do Orquestrador-Juiz aparece assim que a etapa do Juiz terminar.
        </p>
      ),
    },
    {
      id: "plano",
      label: "Plano de aula em DUA",
      content: aula.juiz ? (
        <div className="space-y-6">
          <div className="surface space-y-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <h3 className="text-xl">Plano consolidado em Desenho Universal</h3>
                <p className="mt-1 text-ink-soft">{aula.juiz.plano.objetivo}</p>
              </div>
              <div className="flex flex-wrap gap-2 print:hidden">
                <Button
                  size="sm"
                  variant="secondary"
                  isLoading={baixandoPlano}
                  onClick={() => void handleBaixarPlano()}
                  icon={<Download aria-hidden="true" className="h-4 w-4" />}
                >
                  Baixar plano (.md)
                </Button>
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={() => window.print()}
                  icon={<Printer aria-hidden="true" className="h-4 w-4" />}
                >
                  Imprimir
                </Button>
              </div>
            </div>

            <ol className="space-y-3">
              {aula.juiz.plano.etapas.map((et) => (
                <li
                  key={et.etapa_id}
                  className="rounded-card border border-line bg-paper p-4"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <span className="font-bold text-board">
                      {et.etapa_id.toUpperCase()} · {et.titulo}
                    </span>
                    <Badge tone="neutral">{et.minutos} min</Badge>
                  </div>
                  <p className="mt-2 text-sm text-ink">{et.descricao}</p>
                  <p className="mt-2 text-xs text-ink-soft">
                    Recursos:{" "}
                    {et.recursos.map((r) => RECURSO_ORQ_ROTULOS[r]).join(", ")}
                  </p>
                </li>
              ))}
            </ol>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <div className="surface space-y-3">
              <h3 className="text-lg">Ajustes universais (DUA)</h3>
              <ul className="space-y-2 text-sm">
                {aula.juiz.ajustes_dua.map((aj, idx) => (
                  <li
                    key={idx}
                    className="rounded-control border border-board-line bg-board-tint p-3"
                  >
                    <p className="font-bold text-ink">{aj.descricao}</p>
                    <p className="mt-1 text-xs text-ink-soft">
                      Etapas: {aj.etapa_ids.join(", ")} · Beneficia:{" "}
                      {aj.beneficiados
                        .map((b) => nomeExibicaoAgente(b, nomesLocais))
                        .join(", ")}
                    </p>
                  </li>
                ))}
              </ul>
            </div>

            <div className="surface space-y-3">
              <h3 className="text-lg">
                Vetos por restrições reais da sala ({aula.juiz.vetos.length})
              </h3>
              {aula.juiz.vetos.length ? (
                <ul className="space-y-2 text-sm">
                  {aula.juiz.vetos.map((v, idx) => (
                    <li
                      key={idx}
                      className="rounded-control border border-mark-line bg-mark-tint p-3"
                    >
                      <p className="font-bold text-mark-deep">
                        [{nomeExibicaoAgente(v.origem, nomesLocais)}] {v.sugestao}
                      </p>
                      <p className="mt-1 text-xs text-ink">
                        <strong>Restrição:</strong> {v.restricao_violada} — {v.motivo}
                      </p>
                      <p className="mt-1 text-xs text-board">
                        <strong>No lugar:</strong> {v.alternativa}
                      </p>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-sm text-ink-soft">
                  Nenhuma sugestão precisou ser vetada nesta execução.
                </p>
              )}
            </div>
          </div>
        </div>
      ) : (
        <p className="surface text-sm text-ink-soft">
          O Orquestrador-Juiz está consolidando o plano em Desenho Universal…
        </p>
      ),
    },
    {
      id: "pei",
      label: "Adaptações por aluno",
      content: aula.juiz ? (
        <div className="grid gap-4 lg:grid-cols-3">
          {aula.juiz.micro_adaptacoes.map((m) => {
            const perfil = turma.alunos.find((a) => a.agente_id === m.agente_id);
            return (
              <article key={m.agente_id} className="surface space-y-3">
                <h3 className="text-lg">
                  {nomeExibicaoAgente(m.agente_id, nomesLocais)}
                </h3>
                {perfil ? (
                  <div className="space-y-2 text-xs">
                    <p className="text-ink-soft">
                      <strong>Especificidades:</strong>{" "}
                      {perfil.necessidades.join(", ") || "—"}
                    </p>
                    {perfil.lacunas.length ? (
                      <div className="rounded-control border border-line bg-paper p-2.5">
                        <p className="font-bold text-ink">Lacunas mapeadas:</p>
                        <ul className="mt-1 space-y-1 text-ink-soft">
                          {perfil.lacunas.map((l, idx) => (
                            <li key={idx}>
                              <strong>L{idx + 1}:</strong> {l.habilidade} ({l.evidencia})
                            </li>
                          ))}
                        </ul>
                      </div>
                    ) : null}
                  </div>
                ) : null}
                <p className="text-sm italic text-ink-soft">{m.justificativa}</p>
                <ul className="space-y-2 text-sm">
                  {m.itens.map((it, idx) => (
                    <li
                      key={idx}
                      className="rounded-control border border-board-line bg-board-tint p-2.5"
                    >
                      <div className="flex items-center justify-between gap-2 text-xs font-bold text-board">
                        <span>Etapa {it.etapa_id.toUpperCase()}</span>
                        <span>
                          {it.minutos_professor} min prof.
                          {it.lacunas.length ? ` · cobre ${it.lacunas.join(", ")}` : ""}
                        </span>
                      </div>
                      <p className="mt-1 text-ink">{it.acao}</p>
                    </li>
                  ))}
                </ul>
              </article>
            );
          })}
        </div>
      ) : (
        <p className="surface text-sm text-ink-soft">
          As micro-adaptações individuais aparecem assim que o Orquestrador-Juiz terminar.
        </p>
      ),
    },
    {
      id: "slides",
      label: "Documento base para slides",
      content: aula.documento_slides ? (
        <div className="space-y-6">
          <div className="surface space-y-4">
            <div className="flex flex-wrap items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <Presentation aria-hidden="true" className="h-5 w-5 text-board" />
                  <h3 className="text-xl">{aula.documento_slides.titulo_deck}</h3>
                </div>
                <p className="mt-1 text-sm text-ink-soft">
                  {aula.documento_slides.objetivo_apresentacao}
                </p>
                <p className="mt-1 text-xs text-board">
                  <strong>Ancoragem no conteúdo base:</strong>{" "}
                  {aula.documento_slides.fonte_conteudo_base}
                </p>
              </div>
              <Button
                variant="secondary"
                size="sm"
                isLoading={baixandoSlides}
                onClick={() => void handleBaixarSlides()}
                icon={<Download aria-hidden="true" className="h-4 w-4" />}
              >
                Baixar documento de slides (.md)
              </Button>
            </div>

            <div className="rounded-card border border-line bg-paper p-3 text-xs">
              <p className="font-bold text-ink">
                Diretrizes visuais DUA aplicadas a todas as lâminas:
              </p>
              <ul className="mt-1 list-disc space-y-0.5 pl-5 text-ink-soft">
                {aula.documento_slides.diretrizes_visuais_dua.map((d) => (
                  <li key={d}>{d}</li>
                ))}
              </ul>
            </div>
          </div>

          <div className="grid gap-4 md:grid-cols-2">
            {aula.documento_slides.laminas.map((lam) => (
              <article key={lam.numero} className="surface space-y-3">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line pb-2">
                  <span className="font-display text-base font-bold text-ink">
                    Lâmina {lam.numero}: {lam.titulo}
                  </span>
                  <div className="flex items-center gap-1.5">
                    <Badge tone="info">
                      {LAYOUT_SLIDE_ROTULOS[lam.layout_sugerido] ?? lam.layout_sugerido}
                    </Badge>
                    <Badge tone="neutral">
                      {lam.etapa_id.toUpperCase()} · {lam.tempo_min} min
                    </Badge>
                  </div>
                </div>

                <div>
                  <p className="text-xs font-bold text-ink-soft">Texto visível no slide</p>
                  <ul className="mt-1 list-disc space-y-1 pl-5 text-sm text-ink">
                    {lam.topicos_slide.map((t) => (
                      <li key={t}>{t}</li>
                    ))}
                  </ul>
                </div>

                <div className="rounded-control border border-pen-line bg-pen-tint p-2.5 text-xs">
                  <strong className="text-pen">Esquema / elemento visual a gerar:</strong>{" "}
                  <span className="text-ink">{lam.elemento_visual}</span>
                </div>

                {lam.exemplo_ou_exercicio ? (
                  <p className="text-xs text-ink">
                    <strong>Exemplo / exercício:</strong> {lam.exemplo_ou_exercicio}
                  </p>
                ) : null}

                <div className="rounded-control border border-board-line bg-board-tint p-2.5 text-xs">
                  <strong className="text-board">Se a sala não tiver projetor (quadro):</strong>{" "}
                  <span className="text-ink">{lam.modo_quadro_sem_projetor}</span>
                </div>

                <p className="text-xs text-ink-soft">
                  <strong>Fala do professor:</strong> {lam.notas_fala_professor}
                </p>
              </article>
            ))}
          </div>
        </div>
      ) : (
        <p className="surface text-sm text-ink-soft">
          O documento base para futura geração de slides é estruturado logo após a arbitragem do Orquestrador-Juiz…
        </p>
      ),
    },
  ];

  return (
    <section className="space-y-6" aria-labelledby="orq-titulo">
      <div className="surface space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 id="orq-titulo" className="text-2xl">
              {aula.disciplina}: {aula.assunto}
            </h2>
            <p className="text-sm text-ink-soft">
              {aula.possui_conteudo_base
                ? `Com conteúdo base: ${aula.titulo_conteudo_base || "capítulo do livro enviado"}`
                : "Gerado a partir da disciplina, do assunto e do contexto da turma"}
            </p>
          </div>
          <div className="flex items-center gap-2">
            {conectado ? (
              <Badge tone="info">Transmitindo eventos ao vivo</Badge>
            ) : null}
            <Badge
              tone={
                aula.status === "CONCLUIDA"
                  ? "success"
                  : aula.status === "FALHOU"
                    ? "danger"
                    : "warning"
              }
            >
              {aula.progresso_pct}%
            </Badge>
          </div>
        </div>

        <div
          className="h-3 overflow-hidden rounded-badge bg-line"
          role="progressbar"
          aria-label="Progresso da orquestração"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={aula.progresso_pct}
        >
          <div
            className="h-full bg-board transition-[width] duration-500"
            style={{ width: `${aula.progresso_pct}%` }}
          />
        </div>

        <ol className="grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {ETAPAS_BARRA.map((etapa, idx) => {
            const concluida = aula.status === "CONCLUIDA" || idx < atual;
            const rodando = aula.status !== "FALHOU" && idx === atual;
            const falhou = aula.status === "FALHOU" && idx === Math.max(0, atual);
            return (
              <li
                key={etapa.id}
                className={cn(
                  "flex items-center gap-2 border-t-2 pt-2 text-xs",
                  concluida && "border-board text-ink",
                  rodando && "border-pen font-bold text-pen",
                  falhou && "border-mark font-bold text-mark-deep",
                  !concluida && !rodando && !falhou && "border-line text-ink-soft",
                )}
              >
                {concluida ? (
                  <Check aria-hidden="true" className="h-4 w-4 shrink-0 text-board" />
                ) : rodando ? (
                  <Loader2
                    aria-hidden="true"
                    className="h-4 w-4 shrink-0 animate-spin text-pen"
                  />
                ) : falhou ? (
                  <AlertTriangle
                    aria-hidden="true"
                    className="h-4 w-4 shrink-0 text-mark"
                  />
                ) : null}
                <span>{etapa.rotulo}</span>
              </li>
            );
          })}
        </ol>

        {aula.erro ? (
          <p role="alert" className="notice notice-error font-bold">
            {aula.erro}
          </p>
        ) : null}

        {aula.mensagens.length ? (
          <details open={aula.status !== "CONCLUIDA"} className="rounded-card border border-line bg-paper p-3">
            <summary className="cursor-pointer text-sm font-bold text-ink">
              Trilha ao vivo de mensagens entre agentes e Orquestrador ({aula.mensagens.length})
            </summary>
            <ul className="mt-2 max-h-52 space-y-1 overflow-y-auto font-sans text-xs">
              {aula.mensagens.map((m) => (
                <li key={m.seq} className="flex flex-wrap gap-x-2 border-b border-line/60 py-1">
                  <span className="tabular-nums text-ink-faint">
                    [{(m.t_ms / 1000).toFixed(1)}s · R{m.rodada}]
                  </span>
                  <strong className="text-board">
                    {nomeExibicaoAgente(m.de, nomesLocais)} →{" "}
                    {nomeExibicaoAgente(m.para, nomesLocais)}:
                  </strong>
                  <span className="text-ink">{m.resumo}</span>
                </li>
              ))}
            </ul>
          </details>
        ) : null}
      </div>

      <Tabs
        items={abas}
        value={aba}
        onChange={setAba}
        label="Entregas da orquestração"
      />

      <details className="border-t border-line pt-3 text-sm print:hidden">
        <summary className="cursor-pointer font-bold text-ink-soft hover:text-ink">
          Bastidores técnicos (DeepSeek V4.1 Flash): tempos, tokens e custo
        </summary>
        <div className="mt-3 grid gap-6 md:grid-cols-2">
          <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-1">
            <dt className="text-ink-soft">Modelo rápido / agentes / slides</dt>
            <dd className="font-bold">{aula.modelos.rapido}</dd>
            <dt className="text-ink-soft">Modelo do Orquestrador-Juiz</dt>
            <dd className="font-bold">
              {aula.modelos.juiz} (raciocínio: {aula.modelos.raciocinio_juiz})
            </dd>
            <dt className="text-ink-soft">Planejador</dt>
            <dd className="tabular-nums">{duracao(aula.etapas_ms.planejador)}</dd>
            <dt className="text-ink-soft">Rodada 1 (paralelo)</dt>
            <dd className="tabular-nums">{duracao(aula.etapas_ms.rodada_1)}</dd>
            <dt className="text-ink-soft">Rodada 2 (mural paralelo)</dt>
            <dd className="tabular-nums">{duracao(aula.etapas_ms.rodada_2)}</dd>
            <dt className="text-ink-soft">Orquestrador-Juiz</dt>
            <dd className="tabular-nums">{duracao(aula.etapas_ms.juiz)}</dd>
            <dt className="text-ink-soft">Documento base de slides</dt>
            <dd className="tabular-nums">{duracao(aula.etapas_ms.slides_base)}</dd>
            <dt className="text-ink-soft">Custo total desta execução</dt>
            <dd className="font-bold tabular-nums">
              US$ {aula.custo_total_usd.toFixed(4)} (R$ {aula.custo_total_brl.toFixed(3)})
            </dd>
          </dl>
          <div className="max-h-56 overflow-y-auto rounded-card border border-line bg-paper p-3 text-xs">
            <p className="font-bold text-ink">Chamadas individuais ({aula.chamadas.length}):</p>
            <ul className="mt-1 space-y-1 text-ink-soft">
              {aula.chamadas.map((c, idx) => (
                <li key={idx} className="tabular-nums">
                  <strong>{c.papel}</strong> · {duracao(c.fim_ms - c.inicio_ms)} · in{" "}
                  {c.tokens_entrada} / out {c.tokens_saida}
                  {c.tokens_raciocinio ? ` (raz. ${c.tokens_raciocinio})` : ""} · tent.{" "}
                  {c.tentativas}
                </li>
              ))}
            </ul>
          </div>
        </div>
      </details>
    </section>
  );
}
