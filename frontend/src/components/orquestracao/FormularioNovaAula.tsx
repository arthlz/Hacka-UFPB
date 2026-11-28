"use client";

import { BookOpen, Check, FileUp, GraduationCap, Play, Sparkles } from "lucide-react";
import { useEffect, useState } from "react";

import { ApiRequestError } from "../../lib/api";
import { cn } from "../../lib/cn";
import { nomeExibicaoAgente } from "../../lib/cofreNomes";
import { EXEMPLO_AULA_FORM } from "../../lib/exemploOrquestracao";
import {
  extrairConteudoBase,
  iniciarAulaOrquestrada,
  RECURSO_ORQ_ROTULOS,
  sugerirHabilidadesBNCC,
  type SugestoesBNCC,
  type TurmaOrquestrada,
} from "../../lib/orquestracaoApi";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";

export function FormularioNovaAula({
  turma,
  nomesLocais,
  emExecucao,
  onIniciada,
  disciplinaInicial = "Matemática",
}: {
  turma: TurmaOrquestrada;
  nomesLocais: Record<string, string>;
  emExecucao: boolean;
  onIniciada: (aulaId: string) => void;
  /** A disciplina já vem do contexto da sala; o professor só ajusta se precisar. */
  disciplinaInicial?: string;
}) {
  const [disciplina, setDisciplina] = useState(disciplinaInicial);
  const [assunto, setAssunto] = useState("");
  const [tituloBase, setTituloBase] = useState("");
  const [conteudoBase, setConteudoBase] = useState("");
  const [rodadas, setRodadas] = useState<1 | 2>(2);
  const [habilidadesEscolhidas, setHabilidadesEscolhidas] = useState<string[]>([]);
  const [sugestoes, setSugestoes] = useState<SugestoesBNCC | null>(null);
  const [carregandoSugestoes, setCarregandoSugestoes] = useState(false);
  const [extraindoArquivo, setExtraindoArquivo] = useState(false);
  const [iniciando, setIniciando] = useState(false);
  const [infoExtracao, setInfoExtracao] = useState<string | null>(null);
  const [erro, setErro] = useState<string | null>(null);

  useEffect(() => {
    const termo = assunto.trim();
    if (disciplina.trim().length < 2 || (termo.length > 0 && termo.length < 3)) {
      setSugestoes(null);
      return;
    }
    let ativo = true;
    setCarregandoSugestoes(true);
    const timer = setTimeout(() => {
      sugerirHabilidadesBNCC({
        disciplina,
        serie: turma.turma.serie,
        assunto: termo,
        tituloConteudoBase: tituloBase.trim(),
      })
        .then((resp) => {
          if (!ativo) return;
          setSugestoes(resp);
          setHabilidadesEscolhidas((atuais) => {
            if (atuais.length > 0) return atuais;
            const melhor = resp.sugestoes[0];
            return melhor && melhor.aderencia >= 60 ? [melhor.codigo] : [];
          });
        })
        .catch(() => {
          if (ativo) setSugestoes(null);
        })
        .finally(() => {
          if (ativo) setCarregandoSugestoes(false);
        });
    }, 450);
    return () => {
      ativo = false;
      clearTimeout(timer);
      setCarregandoSugestoes(false);
    };
  }, [disciplina, assunto, tituloBase, turma.turma.serie]);

  const alternarHabilidade = (codigo: string) => {
    setHabilidadesEscolhidas((atuais) =>
      atuais.includes(codigo)
        ? atuais.filter((c) => c !== codigo)
        : atuais.length >= 3
          ? atuais
          : [...atuais, codigo],
    );
  };

  const preencherExemploAula = () => {
    setDisciplina(EXEMPLO_AULA_FORM.disciplina);
    setAssunto(EXEMPLO_AULA_FORM.assunto);
    setTituloBase(EXEMPLO_AULA_FORM.titulo_conteudo_base);
    setConteudoBase(EXEMPLO_AULA_FORM.conteudo_base);
    setHabilidadesEscolhidas(["EF07MA18"]);
    setInfoExtracao("Exemplo de capítulo do livro carregado.");
    setErro(null);
  };

  const enviarArquivoCapitulo = async (arquivo: File | null) => {
    if (!arquivo) return;
    setExtraindoArquivo(true);
    setErro(null);
    setInfoExtracao(null);
    try {
      const { conteudo } = await extrairConteudoBase(arquivo);
      setTituloBase(conteudo.titulo_sugerido);
      setConteudoBase(conteudo.texto_limpo);
      setInfoExtracao(
        `Extraído de ${conteudo.total_paginas} ${
          conteudo.total_paginas === 1 ? "página" : "páginas"
        } (${conteudo.caracteres.toLocaleString("pt-BR")} caracteres; dados pessoais removidos: ${conteudo.entidades_removidas}).`,
      );
    } catch (e) {
      setErro(
        e instanceof ApiRequestError
          ? e.message
          : "Não foi possível ler o capítulo enviado.",
      );
    } finally {
      setExtraindoArquivo(false);
    }
  };

  const disparar = async () => {
    setErro(null);
    if (!disciplina.trim() || !assunto.trim()) {
      setErro("Informe a disciplina e o assunto da aula.");
      return;
    }
    setIniciando(true);
    try {
      const resp = await iniciarAulaOrquestrada(turma.id, {
        disciplina: disciplina.trim(),
        assunto: assunto.trim(),
        titulo_conteudo_base: tituloBase.trim(),
        conteudo_base: conteudoBase.trim(),
        rodadas,
        habilidades_escolhidas: habilidadesEscolhidas,
      });
      onIniciada(resp.aula_id);
    } catch (e) {
      setErro(
        e instanceof ApiRequestError
          ? e.message
          : "Não foi possível iniciar a orquestração.",
      );
    } finally {
      setIniciando(false);
    }
  };

  return (
    <form
      className="surface space-y-5"
      onSubmit={(e) => {
        e.preventDefault();
        void disparar();
      }}
    >
      <div className="flex flex-wrap items-start justify-between gap-3 border-b border-line pb-4">
        <div>
          <h2 className="text-xl">Planejar nova aula para {turma.nome}</h2>
          <p className="mt-1 text-sm text-ink-soft">
            {turma.turma.serie} · {turma.turma.total_alunos} alunos ·{" "}
            <strong>{turma.sala.total_cadeiras} cadeiras confirmadas</strong> ·{" "}
            {turma.turma.duracao_min} min · recursos:{" "}
            {turma.turma.recursos.map((r) => RECURSO_ORQ_ROTULOS[r]).join(", ")}.
          </p>
          {turma.alunos.length ? (
            <div className="mt-2 flex flex-wrap gap-2">
              {turma.alunos.map((a) => (
                <Badge key={a.agente_id} tone="neutral">
                  {nomeExibicaoAgente(a.agente_id, nomesLocais)} ·{" "}
                  {a.necessidades.join(", ") || "acompanhado"}
                </Badge>
              ))}
            </div>
          ) : null}
        </div>

        <Button
          variant="secondary"
          size="sm"
          onClick={preencherExemploAula}
          disabled={emExecucao || iniciando}
          icon={<Sparkles aria-hidden="true" className="h-4 w-4" />}
        >
          Preencher exemplo (Equações + Capítulo)
        </Button>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <label className="field-label">
          Disciplina (obrigatório)
          <input
            value={disciplina}
            onChange={(e) => setDisciplina(e.target.value)}
            placeholder="Ex.: Matemática"
            className="field"
            required
          />
        </label>
        <label className="field-label">
          Assunto da aula (obrigatório)
          <input
            value={assunto}
            onChange={(e) => setAssunto(e.target.value)}
            placeholder="Ex.: Equações do primeiro grau"
            className="field"
            required
          />
        </label>
      </div>

      <div className="space-y-3 rounded-card border border-line bg-paper p-4">
        <div className="flex items-start gap-2">
          <GraduationCap aria-hidden="true" className="mt-0.5 h-5 w-5 text-board" />
          <div>
            <p className="text-sm font-bold text-ink">
              O que a BNCC pede nesta aula
            </p>
            <p className="text-xs text-ink-soft">
              Sugerimos pelas habilidades do {turma.turma.serie} ligadas ao assunto que você
              digitou. Você só confirma — não precisa abrir o documento da BNCC para descobrir o
              código.
            </p>
          </div>
        </div>

        {carregandoSugestoes ? (
          <p className="text-xs font-bold text-ink-soft">Procurando habilidades…</p>
        ) : null}

        {sugestoes && sugestoes.sugestoes.length > 0 ? (
          <ul className="space-y-2">
            {sugestoes.sugestoes.map((s, i) => {
              const marcada = habilidadesEscolhidas.includes(s.codigo);
              return (
                <li key={s.codigo}>
                  <label
                    className={cn(
                      "flex cursor-pointer gap-2.5 rounded-control border p-3 transition-colors",
                      marcada
                        ? "border-board bg-board-tint"
                        : "border-line bg-sheet hover:border-line-strong",
                    )}
                  >
                    <input
                      type="checkbox"
                      checked={marcada}
                      onChange={() => alternarHabilidade(s.codigo)}
                      className="mt-1 h-4 w-4 accent-board"
                      disabled={emExecucao}
                    />
                    <span className="min-w-0">
                      <span className="flex flex-wrap items-center gap-2">
                        <span className="text-sm font-bold text-ink">
                          {s.para_o_professor}
                        </span>
                        {i === 0 && !marcada ? (
                          <Badge tone="info">mais próxima do seu assunto</Badge>
                        ) : null}
                      </span>
                      <span className="mt-1 block text-xs text-ink-soft">
                        {s.objeto} · {s.motivo}
                      </span>
                      <span className="mt-0.5 block font-mono text-[11px] text-ink-faint">
                        {s.codigo} · {s.unidade}
                      </span>
                    </span>
                  </label>
                </li>
              );
            })}
          </ul>
        ) : null}

        {sugestoes?.aviso ? (
          <p className="text-xs text-ink-soft">{sugestoes.aviso}</p>
        ) : null}

        <p className="text-xs text-ink-faint">
          Pode deixar sem marcar: o planejador escolhe a habilidade e registra a dúvida no plano
          para você conferir depois. Marcar aqui só garante que a aula siga exatamente o que você
          confirmou.
        </p>
      </div>

      <div className="space-y-3 rounded-card border border-line bg-paper p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <BookOpen aria-hidden="true" className="h-5 w-5 text-board" />
            <div>
              <p className="text-sm font-bold text-ink">
                Conteúdo base da aula — opcional (ex.: capítulo do livro didático ou apostila)
              </p>
              <p className="text-xs text-ink-soft">
                Usado pelos agentes para ancorar exemplos e exercícios e para gerar o{" "}
                <strong>documento base estruturado para futura geração de slides</strong>.
              </p>
            </div>
          </div>

          <label className="inline-flex min-h-10 cursor-pointer items-center gap-2 rounded-control border border-line-strong bg-sheet px-3 py-1.5 text-sm font-bold text-ink hover:border-board hover:text-board">
            <FileUp aria-hidden="true" className="h-4 w-4" />
            {extraindoArquivo ? "Lendo capítulo…" : "Importar capítulo (PDF, TXT ou MD)"}
            <input
              type="file"
              accept=".pdf,.txt,.md,application/pdf,text/plain,text/markdown"
              className="sr-only"
              disabled={extraindoArquivo || emExecucao}
              onChange={(e) => void enviarArquivoCapitulo(e.target.files?.[0] ?? null)}
            />
          </label>
        </div>

        {infoExtracao ? (
          <p className="text-xs font-bold text-board">{infoExtracao}</p>
        ) : null}

        <label className="field-label">
          Título ou referência do capítulo/conteúdo base (opcional)
          <input
            value={tituloBase}
            onChange={(e) => setTituloBase(e.target.value)}
            placeholder="Ex.: Capítulo 4 — Livro do 7º Ano: Equações do 1º grau"
            className="field"
          />
        </label>

        <label className="field-label">
          Texto do capítulo / conteúdo base (cole aqui ou importe acima)
          <textarea
            rows={5}
            value={conteudoBase}
            onChange={(e) => setConteudoBase(e.target.value)}
            placeholder="Opcional: cole trechos, definições, exemplos e lista de exercícios do livro que pretende usar nesta aula…"
            className="field text-sm"
          />
        </label>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <label className="flex flex-wrap items-center gap-2 text-sm font-bold">
            <span>Quanto os agentes conversam entre si:</span>
            <select
              value={rodadas}
              onChange={(e) => setRodadas(Number(e.target.value) as 1 | 2)}
              className="rounded-control border border-line-strong bg-sheet px-3 py-1.5 font-normal"
            >
              <option value={2}>Conversa completa: cada aluno lê a aula e responde aos colegas</option>
              <option value={1}>Conversa curta: cada aluno só dá a primeira opinião</option>
            </select>
          </label>
          <p className="mt-1 text-xs text-ink-soft">
            {rodadas === 2
              ? "Recomendado. Os agentes discordam, se apoiam e o Juiz resolve os conflitos antes de fechar o plano."
              : "Mais rápido e mais barato. Os agentes não reagem uns aos outros, então há menos ajustes finos."}
          </p>
        </div>

        <Button
          type="submit"
          size="lg"
          isLoading={iniciando || emExecucao}
          icon={<Play aria-hidden="true" className="h-5 w-5" />}
        >
          {emExecucao ? "Orquestração em andamento…" : "Executar orquestração multiagente (DeepSeek)"}
        </Button>
      </div>

      {erro ? (
        <p role="alert" className="notice notice-error font-bold">
          {erro}
        </p>
      ) : null}
    </form>
  );
}
