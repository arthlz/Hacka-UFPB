"use client";

import { Camera, CheckCircle2, Plus, Sparkles, Trash2 } from "lucide-react";
import { useState } from "react";

import { ApiRequestError } from "../../lib/api";
import { posIgual, reconciliarCadeirasCliente } from "../../lib/atritoEspacial";
import { salvarNomesTurma } from "../../lib/cofreNomes";
import { countFaces } from "../../lib/photo";
import { EXEMPLO_TURMA_FORM } from "../../lib/exemploOrquestracao";
import {
  analisarImagensSala,
  criarTurmaOrquestrada,
  ESTRUTURA_ROTULOS,
  NIVEL_ROTULOS,
  PAREDE_ROTULOS,
  RECURSO_ORQ_ROTULOS,
  TRECHO_ROTULOS,
  type AnaliseVisualSala,
  type Estrutura,
  type Nivel,
  type Parede,
  type Pos,
  type RecursoOrq,
  type SalaConfirmada,
  type TipoEstrutura,
  type Trecho,
  type TurmaOrquestrada,
} from "../../lib/orquestracaoApi";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";
import { GradeEditorSala } from "./MapaSalaViva";

interface AlunoRascunho {
  nomeLocal: string;
  descricao: string;
  posicao: Pos | null;
}

const TODOS_RECURSOS = Object.keys(RECURSO_ORQ_ROTULOS) as RecursoOrq[];
const TIPOS_ESTRUTURA = Object.keys(ESTRUTURA_ROTULOS) as TipoEstrutura[];
const PAREDES = Object.keys(PAREDE_ROTULOS) as Parede[];
const TRECHOS = Object.keys(TRECHO_ROTULOS) as Trecho[];

const SALA_INICIAL: SalaConfirmada = {
  total_cadeiras: 30,
  grade: { cols: 6, filas: 5 },
  estruturas: [
    { tipo: "quadro", parede: "frente", trecho: "inteiro", descricao: "Quadro branco" },
    { tipo: "janela", parede: "esquerda", trecho: "inteiro", ruido: "medio", descricao: "" },
    { tipo: "porta", parede: "fundo", trecho: "fim", ruido: "medio", descricao: "" },
  ],
  celulas_bloqueadas: [],
  carteiras_moveis: true,
  ancora: null,
  origem_layout: "manual",
};

function mensagemErro(e: unknown): string {
  if (e instanceof ApiRequestError) return e.message;
  return "Não foi possível concluir a operação. Verifique a conexão com a API.";
}

export function ConfiguradorTurmaSala({
  onTurmaCriada,
}: {
  onTurmaCriada: (turma: TurmaOrquestrada) => void;
}) {
  const [nome, setNome] = useState("");
  const [serie, setSerie] = useState("7º ano EF");
  const [totalAlunos, setTotalAlunos] = useState(35);
  const [duracaoMin, setDuracaoMin] = useState(50);
  const [mediador, setMediador] = useState(false);
  const [ruidoBase, setRuidoBase] = useState<Nivel>("medio");
  const [recursos, setRecursos] = useState<RecursoOrq[]>(["quadro", "livro_didatico"]);
  const [descricaoTurma, setDescricaoTurma] = useState("");
  const [dinamicaSala, setDinamicaSala] = useState("");

  const [imagensSala, setImagensSala] = useState<File[]>([]);
  const [semPessoas, setSemPessoas] = useState(false);
  const [rostos, setRostos] = useState({ checked: true, found: 0 });
  const [obsSala, setObsSala] = useState("");
  const [analisandoSala, setAnalisandoSala] = useState(false);
  const [analiseVisual, setAnaliseVisual] = useState<AnaliseVisualSala | null>(null);
  const [cadeirasConfirmadasCheck, setCadeirasConfirmadasCheck] = useState(true);

  const [sala, setSala] = useState<SalaConfirmada>(SALA_INICIAL);
  const [alunos, setAlunos] = useState<AlunoRascunho[]>([
    { nomeLocal: "", descricao: "", posicao: { col: 0, fila: 2 } },
  ]);
  const [pincel, setPincel] = useState<string>("ALUNO_01");
  const [salvando, setSalvando] = useState(false);
  const [erro, setErro] = useState<string | null>(null);

  const posicoesOcupadas = (listaAlunos = alunos, anc = sala.ancora): Pos[] => {
    const lista: Pos[] = [];
    if (anc) lista.push(anc);
    for (const a of listaAlunos) {
      if (a.posicao) lista.push(a.posicao);
    }
    return lista;
  };

  const preencherExemplo = () => {
    setNome(EXEMPLO_TURMA_FORM.nome);
    setSerie(EXEMPLO_TURMA_FORM.serie);
    setTotalAlunos(EXEMPLO_TURMA_FORM.total_alunos);
    setDuracaoMin(EXEMPLO_TURMA_FORM.duracao_min);
    setMediador(EXEMPLO_TURMA_FORM.mediador);
    setRecursos([...EXEMPLO_TURMA_FORM.recursos]);
    setRuidoBase(EXEMPLO_TURMA_FORM.nivel_ruido_base);
    setDescricaoTurma(EXEMPLO_TURMA_FORM.descricao_turma);
    setDinamicaSala(EXEMPLO_TURMA_FORM.dinamica_sala);
    setSala(structuredClone(EXEMPLO_TURMA_FORM.sala));
    setAlunos(structuredClone(EXEMPLO_TURMA_FORM.alunos));
    setPincel("ALUNO_01");
    setCadeirasConfirmadasCheck(true);
    setErro(null);
  };

  const escolherImagens = async (arquivos: File[]) => {
    setImagensSala(arquivos);
    setSemPessoas(false);
    const leituras = await Promise.all(arquivos.map(countFaces));
    setRostos({
      checked: leituras.every((l) => l.checked),
      found: leituras.reduce((total, l) => total + l.found, 0),
    });
  };

  const rodarAnaliseVisual = async () => {
    if (!imagensSala.length) {
      setErro("Selecione de 1 a 4 imagens da sala para rodar a análise visual.");
      return;
    }
    setAnalisandoSala(true);
    setErro(null);
    try {
      const { analise } = await analisarImagensSala(imagensSala, obsSala, semPessoas);
      setAnaliseVisual(analise);
      setCadeirasConfirmadasCheck(false);
      // Aplica o rascunho lido pelo DeepSeek para o professor revisar e confirmar
      const novosAlunos = [...alunos];
      for (const m of analise.marcadores) {
        const num = Number(m.marcador.replace(/\D+/g, ""));
        if (num >= 1 && num <= novosAlunos.length) {
          novosAlunos[num - 1] = { ...novosAlunos[num - 1], posicao: m.posicao };
        }
      }
      setAlunos(novosAlunos);
      setSala({
        total_cadeiras: analise.total_cadeiras,
        grade: analise.grade_sugerida,
        estruturas: analise.estruturas,
        celulas_bloqueadas: analise.celulas_sem_carteira,
        carteiras_moveis: analise.carteiras_moveis,
        ancora: analise.ancora_sugerida,
        origem_layout: "foto_confirmada",
      });
      setRecursos((atuais) =>
        Array.from(new Set<RecursoOrq>([...atuais, ...analise.recursos_detectados])),
      );
    } catch (e) {
      setErro(mensagemErro(e));
    } finally {
      setAnalisandoSala(false);
    }
  };

  const atualizarCadeirasOuGrade = (
    novoTotalCadeiras: number,
    novaGrade = sala.grade,
  ) => {
    const rec = reconciliarCadeirasCliente(
      novoTotalCadeiras,
      novaGrade,
      sala.celulas_bloqueadas,
      posicoesOcupadas(),
    );
    setSala((atual) => ({
      ...atual,
      total_cadeiras: rec.totalCadeiras,
      grade: rec.grade,
      celulas_bloqueadas: rec.celulasBloqueadas,
    }));
  };

  const clicarCelulaGrade = (pos: Pos) => {
    if (pincel === "SEM_CADEIRA") {
      const jaBloqueada = sala.celulas_bloqueadas.some((b) => posIgual(b, pos));
      if (!jaBloqueada && posicoesOcupadas().some((o) => posIgual(o, pos))) {
        return;
      }
      const novasBloqueadas = jaBloqueada
        ? sala.celulas_bloqueadas.filter((b) => !posIgual(b, pos))
        : [...sala.celulas_bloqueadas, pos];
      setSala((atual) => ({
        ...atual,
        celulas_bloqueadas: novasBloqueadas,
        total_cadeiras: atual.grade.cols * atual.grade.filas - novasBloqueadas.length,
      }));
      return;
    }

    if (sala.celulas_bloqueadas.some((b) => posIgual(b, pos))) return;

    if (pincel === "ANCORA") {
      setAlunos((prev) =>
        prev.map((a) => (posIgual(a.posicao, pos) ? { ...a, posicao: null } : a)),
      );
      setSala((atual) => ({
        ...atual,
        ancora: posIgual(atual.ancora, pos) ? null : pos,
      }));
      return;
    }

    const idx = Number(pincel.replace("ALUNO_", "")) - 1;
    if (idx < 0 || idx >= alunos.length) return;
    if (posIgual(sala.ancora, pos)) {
      setSala((atual) => ({ ...atual, ancora: null }));
    }
    setAlunos((prev) =>
      prev.map((a, i) => {
        if (i === idx) {
          return { ...a, posicao: posIgual(a.posicao, pos) ? null : pos };
        }
        return posIgual(a.posicao, pos) ? { ...a, posicao: null } : a;
      }),
    );
  };

  const alternarRecurso = (r: RecursoOrq) => {
    setRecursos((prev) =>
      prev.includes(r) ? prev.filter((x) => x !== r) : [...prev, r],
    );
  };

  const adicionarAluno = () => {
    if (alunos.length >= 10) return;
    const novoId = `ALUNO_${String(alunos.length + 1).padStart(2, "0")}`;
    setAlunos((prev) => [...prev, { nomeLocal: "", descricao: "", posicao: null }]);
    setPincel(novoId);
  };

  const removerAluno = (idx: number) => {
    setAlunos((prev) => prev.filter((_, i) => i !== idx));
    setPincel("ALUNO_01");
  };

  const salvarTurma = async () => {
    setErro(null);
    if (!nome.trim() || !serie.trim()) {
      setErro("Preencha o nome da turma e a série.");
      return;
    }
    if (descricaoTurma.trim().length < 10 || dinamicaSala.trim().length < 10) {
      setErro("Descreva o perfil geral da turma e a dinâmica da sala de aula.");
      return;
    }
    if (!recursos.length) {
      setErro("Confirme ao menos um recurso disponível na sala.");
      return;
    }
    if (analiseVisual && !cadeirasConfirmadasCheck) {
      setErro(
        "Confirme a quantidade de cadeiras e os itens identificados na análise visual antes de continuar.",
      );
      return;
    }
    for (let i = 0; i < alunos.length; i++) {
      if (alunos[i].descricao.trim().length < 10) {
        setErro(`Escreva a descrição pedagógica do Aluno ${i + 1} (ou remova o cartão vazio).`);
        return;
      }
    }

    setSalvando(true);
    try {
      const { turma } = await criarTurmaOrquestrada({
        nome: nome.trim(),
        serie: serie.trim(),
        total_alunos: totalAlunos,
        duracao_min: duracaoMin,
        mediador,
        recursos,
        nivel_ruido_base: ruidoBase,
        descricao_turma: descricaoTurma.trim(),
        dinamica_sala: dinamicaSala.trim(),
        sala,
        quantidade_com_especificidade: alunos.length,
        alunos: alunos.map((a) => ({
          descricao: a.descricao.trim(),
          posicao: a.posicao,
        })),
      });

      const mapaNomes: Record<string, string> = {};
      alunos.forEach((a, idx) => {
        const alias = `ALUNO_${String(idx + 1).padStart(2, "0")}`;
        if (a.nomeLocal.trim()) mapaNomes[alias] = a.nomeLocal.trim();
      });
      salvarNomesTurma(turma.id, mapaNomes);
      onTurmaCriada(turma);
    } catch (e) {
      setErro(mensagemErro(e));
    } finally {
      setSalvando(false);
    }
  };

  const nomesLocaisRascunho: Record<string, string> = {};
  alunos.forEach((a, i) => {
    const id = `ALUNO_${String(i + 1).padStart(2, "0")}`;
    if (a.nomeLocal.trim()) nomesLocaisRascunho[id] = a.nomeLocal.trim();
  });

  const rotuloPincel =
    pincel === "ANCORA"
      ? "Colega-âncora (AN)"
      : pincel === "SEM_CADEIRA"
        ? "Alternar espaço sem cadeira"
        : `Posicionar ${nomesLocaisRascunho[pincel] || pincel.replace("ALUNO_0", "Aluno ").replace("ALUNO_", "Aluno ")}`;

  return (
    <form
      className="space-y-8"
      onSubmit={(e) => {
        e.preventDefault();
        void salvarTurma();
      }}
    >
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-card border border-board-line bg-board-tint p-4">
        <div>
          <p className="font-bold text-board">
            Configure a turma uma única vez (fica salva para todas as próximas aulas)
          </p>
          <p className="text-sm text-ink-soft">
            Preencha os campos da sua turma real ou carregue um exemplo completo e editável para testar agora.
          </p>
        </div>
        <Button
          variant="secondary"
          size="sm"
          onClick={preencherExemplo}
          icon={<Sparkles aria-hidden="true" className="h-4 w-4" />}
        >
          Preencher exemplo editável (7º ano · 3 alunos)
        </Button>
      </div>

      {/* 1. Análise visual das imagens da sala + confirmação de cadeiras */}
      <section className="surface space-y-5" aria-labelledby="sec-sala-titulo">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h3 id="sec-sala-titulo" className="text-lg">
              1. Ambiente físico da sala e confirmação do número de cadeiras
            </h3>
            <p className="muted mt-1">
              Envie de 1 a 4 fotos da sala para o DeepSeek identificar o que existe no ambiente, ou ajuste a grade diretamente abaixo.
            </p>
          </div>
          <Badge tone="info">DeepSeek Visão</Badge>
        </div>

        <div className="grid gap-4 rounded-card border border-dashed border-line-strong bg-paper p-4 md:grid-cols-[1fr_auto]">
          <div className="space-y-3">
            <label className="field-label">
              Fotos ou mapa da sala de aula (PNG, JPG ou WEBP)
              <input
                type="file"
                multiple
                accept="image/png,image/jpeg,image/webp"
                onChange={(e) => void escolherImagens(Array.from(e.target.files ?? []).slice(0, 4))}
                className="mt-1 block w-full text-sm"
              />
            </label>
            {rostos.found > 0 ? (
              <p role="alert" className="notice notice-error">
                <strong>
                  Há {rostos.found === 1 ? "um rosto" : `${rostos.found} rostos`} nas imagens.
                </strong>{" "}
                Escolha fotos da sala vazia ou o mapa da sala. Imagens com pessoas não são
                enviadas.
              </p>
            ) : imagensSala.length ? (
              <>
                {!rostos.checked ? (
                  <p className="notice notice-warn">
                    Este navegador não procura rostos sozinho. Olhe cada imagem antes de
                    confirmar.
                  </p>
                ) : null}
                <label className="flex min-h-11 cursor-pointer items-center gap-3 text-sm font-bold text-ink">
                  <input
                    type="checkbox"
                    className="h-5 w-5 shrink-0"
                    checked={semPessoas}
                    onChange={(e) => setSemPessoas(e.target.checked)}
                  />
                  <span>Conferi: as imagens mostram a sala vazia ou o mapa da sala, sem pessoas.</span>
                </label>
              </>
            ) : null}
            <label className="field-label">
              Observação complementar sobre o ambiente (opcional)
              <input
                value={obsSala}
                onChange={(e) => setObsSala(e.target.value)}
                placeholder="Ex.: Janelas da esquerda dão para a quadra com barulho alto; porta no fundo."
                className="field"
              />
            </label>
          </div>
          <div className="flex items-end">
            <Button
              variant="secondary"
              onClick={() => void rodarAnaliseVisual()}
              isLoading={analisandoSala}
              disabled={!imagensSala.length || !semPessoas || rostos.found > 0}
              icon={<Camera aria-hidden="true" className="h-4 w-4" />}
            >
              Analisar imagens com DeepSeek
            </Button>
          </div>
        </div>

        {analiseVisual ? (
          <div className="space-y-3 rounded-card border-2 border-hi-line bg-hi-tint p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="font-bold text-hi-deep">
                O que o DeepSeek identificou nas imagens — confirme antes de salvar
              </p>
              <Badge tone="warning">Confiança visual: {analiseVisual.confianca}</Badge>
            </div>
            <ul className="list-disc space-y-1 pl-5 text-sm text-ink">
              {analiseVisual.itens_observados.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
            <label className="flex cursor-pointer items-start gap-2.5 pt-1 text-sm font-bold text-ink">
              <input
                type="checkbox"
                checked={cadeirasConfirmadasCheck}
                onChange={(e) => setCadeirasConfirmadasCheck(e.target.checked)}
                className="mt-0.5 h-5 w-5"
              />
              <span>
                Conferi e ajustei (se necessário) o número real de cadeiras ({sala.total_cadeiras}), as estruturas e os recursos desta sala.
              </span>
            </label>
          </div>
        ) : null}

        <div className="grid gap-6 lg:grid-cols-[1fr_1.15fr]">
          <div className="space-y-4">
            <div className="grid gap-3 sm:grid-cols-3">
              <label className="field-label">
                Nº de cadeiras na sala
                <input
                  type="number"
                  min={1}
                  max={144}
                  value={sala.total_cadeiras}
                  onChange={(e) => atualizarCadeirasOuGrade(Number(e.target.value) || 1)}
                  className="field font-bold"
                />
              </label>
              <label className="field-label">
                Fileiras (frente→fundo)
                <input
                  type="number"
                  min={2}
                  max={12}
                  value={sala.grade.filas}
                  onChange={(e) =>
                    atualizarCadeirasOuGrade(sala.total_cadeiras, {
                      cols: sala.grade.cols,
                      filas: Number(e.target.value) || 2,
                    })
                  }
                  className="field"
                />
              </label>
              <label className="field-label">
                Cadeiras por fileira
                <input
                  type="number"
                  min={2}
                  max={12}
                  value={sala.grade.cols}
                  onChange={(e) =>
                    atualizarCadeirasOuGrade(sala.total_cadeiras, {
                      cols: Number(e.target.value) || 2,
                      filas: sala.grade.filas,
                    })
                  }
                  className="field"
                />
              </label>
            </div>

            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="field-label">Estruturas nas paredes (quadro, janelas, porta)</span>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() =>
                    setSala((atual) => ({
                      ...atual,
                      estruturas: [
                        ...atual.estruturas,
                        { tipo: "janela", parede: "direita", trecho: "meio", ruido: "medio", descricao: "" },
                      ],
                    }))
                  }
                  icon={<Plus aria-hidden="true" className="h-3.5 w-3.5" />}
                >
                  Estrutura
                </Button>
              </div>
              <div className="space-y-2">
                {sala.estruturas.map((est, idx) => (
                  <div
                    key={`${est.tipo}-${idx}`}
                    className="grid grid-cols-[1fr_1fr_1fr_auto] items-center gap-2 rounded-control border border-line bg-paper p-2 text-xs"
                  >
                    <select
                      aria-label="Tipo da estrutura"
                      value={est.tipo}
                      onChange={(e) => {
                        const copia: Estrutura[] = [...sala.estruturas];
                        copia[idx] = { ...est, tipo: e.target.value as TipoEstrutura };
                        setSala((atual) => ({ ...atual, estruturas: copia }));
                      }}
                      className="rounded-control border border-line-strong bg-sheet px-2 py-1.5"
                    >
                      {TIPOS_ESTRUTURA.map((t) => (
                        <option key={t} value={t}>
                          {ESTRUTURA_ROTULOS[t]}
                        </option>
                      ))}
                    </select>
                    <select
                      aria-label="Parede"
                      value={`${est.parede}:${est.trecho}`}
                      onChange={(e) => {
                        const [parede, trecho] = e.target.value.split(":") as [Parede, Trecho];
                        const copia = [...sala.estruturas];
                        copia[idx] = { ...est, parede, trecho };
                        setSala((atual) => ({ ...atual, estruturas: copia }));
                      }}
                      className="rounded-control border border-line-strong bg-sheet px-2 py-1.5"
                    >
                      {PAREDES.flatMap((p) =>
                        TRECHOS.map((tr) => (
                          <option key={`${p}:${tr}`} value={`${p}:${tr}`}>
                            {PAREDE_ROTULOS[p]} ({TRECHO_ROTULOS[tr].toLowerCase()})
                          </option>
                        )),
                      )}
                    </select>
                    <select
                      aria-label="Nível de ruído"
                      value={est.ruido ?? ""}
                      onChange={(e) => {
                        const val = e.target.value as Nivel | "";
                        const copia = [...sala.estruturas];
                        copia[idx] = { ...est, ruido: val || null };
                        setSala((atual) => ({ ...atual, estruturas: copia }));
                      }}
                      className="rounded-control border border-line-strong bg-sheet px-2 py-1.5"
                    >
                      <option value="">Sem ruído</option>
                      <option value="baixo">Ruído baixo</option>
                      <option value="medio">Ruído médio</option>
                      <option value="alto">Ruído alto</option>
                    </select>
                    <button
                      type="button"
                      aria-label="Remover estrutura"
                      onClick={() =>
                        setSala((atual) => ({
                          ...atual,
                          estruturas: atual.estruturas.filter((_, i) => i !== idx),
                        }))
                      }
                      className="p-1 text-ink-soft hover:text-mark-deep"
                    >
                      <Trash2 aria-hidden="true" className="h-4 w-4" />
                    </button>
                  </div>
                ))}
              </div>
            </div>

            <fieldset>
              <legend className="field-label">Recursos confirmados para uso na aula</legend>
              <div className="mt-2 grid gap-2 sm:grid-cols-2">
                {TODOS_RECURSOS.map((r) => (
                  <label key={r} className="flex cursor-pointer items-center gap-2.5 text-sm">
                    <input
                      type="checkbox"
                      checked={recursos.includes(r)}
                      onChange={() => alternarRecurso(r)}
                      className="h-4 w-4"
                    />
                    <span>{RECURSO_ORQ_ROTULOS[r]}</span>
                  </label>
                ))}
              </div>
            </fieldset>
          </div>

          <div className="space-y-3">
            <div className="flex flex-wrap items-center gap-1.5">
              <span className="text-xs font-bold text-ink-soft">Clique na grade para marcar:</span>
              {alunos.map((a, i) => {
                const id = `ALUNO_${String(i + 1).padStart(2, "0")}`;
                return (
                  <Button
                    key={id}
                    size="sm"
                    variant={pincel === id ? "primary" : "secondary"}
                    onClick={() => setPincel(id)}
                  >
                    A{i + 1} {a.nomeLocal.trim() ? `(${a.nomeLocal.trim()})` : ""}
                  </Button>
                );
              })}
              <Button
                size="sm"
                variant={pincel === "ANCORA" ? "primary" : "secondary"}
                onClick={() => setPincel("ANCORA")}
              >
                Âncora (AN)
              </Button>
              <Button
                size="sm"
                variant={pincel === "SEM_CADEIRA" ? "primary" : "secondary"}
                onClick={() => setPincel("SEM_CADEIRA")}
              >
                Sem cadeira (—)
              </Button>
            </div>

            <GradeEditorSala
              sala={sala}
              posicoesAlunos={alunos.map((a, i) => ({
                agenteId: `ALUNO_${String(i + 1).padStart(2, "0")}`,
                posicao: a.posicao,
              }))}
              nomesLocais={nomesLocaisRascunho}
              pincelAtivo={rotuloPincel}
              onClicarCelula={clicarCelulaGrade}
            />
          </div>
        </div>
      </section>

      {/* 2. Descrição geral da turma e dinâmica */}
      <section className="surface space-y-5" aria-labelledby="sec-turma-titulo">
        <h3 id="sec-turma-titulo" className="text-lg">
          2. Contexto da turma geral e dinâmica de sala de aula
        </h3>

        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
          <label className="field-label lg:col-span-2">
            Identificação da turma
            <input
              value={nome}
              onChange={(e) => setNome(e.target.value)}
              placeholder="Ex.: 7º Ano B — Manhã"
              className="field"
              required
            />
          </label>
          <label className="field-label">
            Série / ano
            <input
              value={serie}
              onChange={(e) => setSerie(e.target.value)}
              placeholder="Ex.: 7º ano EF"
              className="field"
              required
            />
          </label>
          <label className="field-label">
            Total de alunos
            <input
              type="number"
              min={1}
              max={80}
              value={totalAlunos}
              onChange={(e) => setTotalAlunos(Number(e.target.value) || 1)}
              className="field"
            />
          </label>
          <label className="field-label">
            Duração (min)
            <input
              type="number"
              min={20}
              max={200}
              value={duracaoMin}
              onChange={(e) => setDuracaoMin(Number(e.target.value) || 50)}
              className="field"
            />
          </label>
        </div>

        <div className="flex flex-wrap items-center gap-6">
          <label className="flex items-center gap-2.5 text-sm font-bold">
            <span>Barulho habitual da turma:</span>
            <select
              value={ruidoBase}
              onChange={(e) => setRuidoBase(e.target.value as Nivel)}
              className="rounded-control border border-line-strong bg-sheet px-3 py-1.5 font-normal"
            >
              {(["baixo", "medio", "alto"] as const).map((n) => (
                <option key={n} value={n}>
                  {NIVEL_ROTULOS[n]}
                </option>
              ))}
            </select>
          </label>
          <label className="flex cursor-pointer items-center gap-2.5 text-sm font-bold">
            <input
              type="checkbox"
              checked={mediador}
              onChange={(e) => setMediador(e.target.checked)}
              className="h-4 w-4"
            />
            Há professor de apoio / mediador em sala
          </label>
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <label className="field-label">
            Descrição da turma de forma geral
            <textarea
              rows={4}
              value={descricaoTurma}
              onChange={(e) => setDescricaoTurma(e.target.value)}
              placeholder="Conhecimentos prévios, nível médio da turma, facilidades e defasagens coletivas…"
              className="field"
              required
            />
          </label>
          <label className="field-label">
            Dinâmica de sala de aula
            <textarea
              rows={4}
              value={dinamicaSala}
              onChange={(e) => setDinamicaSala(e.target.value)}
              placeholder="Ritmo de cópia do quadro, conversa, o que engaja, o que dispersa, regras da escola…"
              className="field"
              required
            />
          </label>
        </div>
      </section>

      {/* 3. Alunos com especificidades */}
      <section className="surface space-y-5" aria-labelledby="sec-alunos-titulo">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h3 id="sec-alunos-titulo" className="text-lg">
              3. Alunos com especificidades ({alunos.length})
            </h3>
            <p className="muted mt-1">
              O nome fica apenas neste navegador; a IA trabalha somente com pseudônimos e remove dados pessoais antes de estruturar os perfis.
            </p>
          </div>
          <Button
            variant="secondary"
            size="sm"
            onClick={adicionarAluno}
            icon={<Plus aria-hidden="true" className="h-4 w-4" />}
          >
            Adicionar aluno com especificidade
          </Button>
        </div>

        {alunos.length === 0 ? (
          <p className="rounded-card border border-dashed border-line-strong p-4 text-sm text-ink-soft">
            Nenhum aluno com especificidade adicionado — a simulação rodará com o Agente Turma. Use o botão acima para adicionar quantos alunos quiser acompanhar.
          </p>
        ) : (
          <div className="grid gap-4 lg:grid-cols-3">
            {alunos.map((aluno, idx) => {
              const alias = `ALUNO_${String(idx + 1).padStart(2, "0")}`;
              return (
                <div
                  key={alias}
                  className="flex flex-col justify-between gap-3 rounded-card border border-line bg-paper p-4"
                >
                  <div className="space-y-3">
                    <div className="flex items-center justify-between gap-2">
                      <Badge tone="success">
                        A{idx + 1} ·{" "}
                        {aluno.posicao
                          ? `cadeira (${aluno.posicao.col},${aluno.posicao.fila})`
                          : "sem cadeira marcada"}
                      </Badge>
                      <button
                        type="button"
                        onClick={() => removerAluno(idx)}
                        className="text-xs font-bold text-mark-deep hover:underline"
                      >
                        Remover
                      </button>
                    </div>

                    <label className="field-label">
                      Como você chama este aluno (só local)
                      <input
                        value={aluno.nomeLocal}
                        onChange={(e) =>
                          setAlunos((prev) =>
                            prev.map((item, i) =>
                              i === idx ? { ...item, nomeLocal: e.target.value } : item,
                            ),
                          )
                        }
                        placeholder={`Ex.: Aluno ${idx + 1}`}
                        className="field"
                      />
                    </label>

                    <label className="field-label">
                      Descrição das especificidades, lacunas e cuidados
                      <textarea
                        rows={6}
                        value={aluno.descricao}
                        onChange={(e) =>
                          setAlunos((prev) =>
                            prev.map((item, i) =>
                              i === idx ? { ...item, descricao: e.target.value } : item,
                            ),
                          )
                        }
                        placeholder="Pontos fortes, onde trava em sala ou provas anteriores, cuidados pedagógicos, emocionais e de ambiente…"
                        className="field text-sm"
                        required
                      />
                    </label>
                  </div>

                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={() => {
                      setPincel(alias);
                      document
                        .getElementById("sec-sala-titulo")
                        ?.scrollIntoView({ behavior: "smooth" });
                    }}
                  >
                    Marcar assento de A{idx + 1} na grade acima
                  </Button>
                </div>
              );
            })}
          </div>
        )}
      </section>

      {erro ? (
        <p role="alert" className="notice notice-error font-bold">
          {erro}
        </p>
      ) : null}

      <div className="flex flex-wrap items-center gap-4">
        <Button
          type="submit"
          size="lg"
          isLoading={salvando}
          icon={<CheckCircle2 aria-hidden="true" className="h-5 w-5" />}
        >
          Confirmar sala ({sala.total_cadeiras} cadeiras) e estruturar turma com DeepSeek
        </Button>
        <span className="text-sm text-ink-soft">
          Estrutura os perfis dos {alunos.length} alunos e da turma com DeepSeek V4.1 Flash.
        </span>
      </div>
    </form>
  );
}
