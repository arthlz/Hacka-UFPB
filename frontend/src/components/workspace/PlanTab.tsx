"use client";

import { ArrowRight, Check, Download } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import { ApiRequestError, downloadBlob, saveLayout } from "../../lib/api";
import { salvarNomesTurma } from "../../lib/cofreNomes";
import {
  atualizarSalaTurma,
  baixarPlanoPdf,
  criarMaterialAvaliacao,
  criarTurmaOrquestrada,
  obterStatusOrquestracao,
  obterTurmaOrquestrada,
  pedirAjustes,
  RECURSO_ORQ_ROTULOS,
  useAulaOrquestradaStream,
  validarPlano,
  type StatusOrquestracao,
  type TurmaOrquestrada,
} from "../../lib/orquestracaoApi";
import {
  fingerprintDaTurma,
  lerVinculo,
  nomesPorAlias,
  payloadDaTurma,
  placementsDoRemanejamento,
  recursosDaSala,
  salvarVinculo,
} from "../../lib/orquestracaoDeTurma";
import { toRoomMap, type RoomCanvas } from "../../lib/room";
import type {
  ClassroomContext,
  ClassroomLayout,
  Placement,
  StudentProfile,
} from "../../types/domain";
import { FormularioNovaAula } from "../orquestracao/FormularioNovaAula";
import { PainelOrquestracaoAoVivo } from "../orquestracao/PainelOrquestracaoAoVivo";
import { Badge } from "../ui/Badge";
import { Button } from "../ui/Button";
import { useToast } from "../ui/Toast";

function mensagemErro(erro: unknown): string {
  return erro instanceof ApiRequestError
    ? erro.message
    : "Não foi possível concluir a operação. Confira a conexão e tente de novo.";
}

/** Etapa "Criar plano de aula": a orquestração com os dados já salvos da turma. */
export function PlanTab({
  classroom,
  canvas,
  layout,
  placements,
  students,
  names,
  onLayout,
  onLesson,
  onGoEvaluate,
  onGoSala,
  onGoAlunos,
  onPlanReady,
}: {
  classroom: ClassroomContext;
  canvas: RoomCanvas;
  layout: ClassroomLayout | null;
  placements: Placement[];
  students: StudentProfile[];
  names: Record<string, string>;
  onLayout: (layout: ClassroomLayout) => void;
  onLesson: (id: string) => void;
  onGoEvaluate: () => void;
  onGoSala: () => void;
  onGoAlunos: () => void;
  onPlanReady: (ready: boolean) => void;
}) {
  const { push } = useToast();
  const [status, setStatus] = useState<StatusOrquestracao | null>(null);
  const [turma, setTurma] = useState<TurmaOrquestrada | null>(null);
  const [aulaId, setAulaId] = useState<string | null>(null);
  const [carregando, setCarregando] = useState(true);
  const [erro, setErro] = useState<string | null>(null);
  const [usando, setUsando] = useState(false);
  const [validando, setValidando] = useState(false);
  const [validada, setValidada] = useState(false);
  const [baixandoPdf, setBaixandoPdf] = useState(false);
  const [ajustes, setAjustes] = useState("");
  const [pedindo, setPedindo] = useState(false);
  const [erroAjustes, setErroAjustes] = useState<string | null>(null);
  const { aula, conectado } = useAulaOrquestradaStream(aulaId);

  const payload = useMemo(
    () => payloadDaTurma(classroom, canvas, placements, students),
    [classroom, canvas, placements, students],
  );
  const fingerprint = useMemo(() => fingerprintDaTurma(payload), [payload]);
  const nomes = useMemo(() => nomesPorAlias(students, names), [students, names]);
  const recursos = useMemo(
    () => recursosDaSala(classroom.available_resources),
    [classroom.available_resources],
  );

  useEffect(() => {
    let ativo = true;
    setCarregando(true);
    setErro(null);
    const vinculo = lerVinculo(classroom.id);
    const reaproveitar =
      vinculo && vinculo.fingerprint === fingerprint ? vinculo : null;
    if (!reaproveitar) {
      setTurma(null);
      setAulaId(null);
    }

    const preparar = async () => {
      const motor = await obterStatusOrquestracao().catch(() => null);
      if (!ativo) return;
      setStatus(motor);

      if (reaproveitar) {
        try {
          const { turma: existente } = await obterTurmaOrquestrada(
            reaproveitar.turmaId,
          );
          if (!ativo) return;
          setTurma(existente);
          salvarNomesTurma(existente.id, nomes);
          setAulaId(reaproveitar.aulaId ?? null);
          setCarregando(false);
          return;
        } catch {
          // Turma removida no servidor: recria com os dados atuais.
        }
      }

      if (!motor) {
        if (ativo) {
          setTurma(null);
          setAulaId(null);
          setCarregando(false);
        }
        return;
      }
      if (!motor.deepseek_ativo) {
        if (ativo) {
          setTurma(null);
          setAulaId(null);
          setCarregando(false);
        }
        return;
      }

      try {
        const { turma: criada } = await criarTurmaOrquestrada(payload);
        if (!ativo) return;
        setTurma(criada);
        salvarNomesTurma(criada.id, nomes);
        salvarVinculo(classroom.id, {
          turmaId: criada.id,
          fingerprint,
          aulaId: null,
          planoGerado: false,
        });
        setAulaId(null);
      } catch (falha) {
        if (ativo) setErro(mensagemErro(falha));
      } finally {
        if (ativo) setCarregando(false);
      }
    };

    void preparar();
    return () => {
      ativo = false;
    };
  }, [classroom.id, fingerprint, nomes, payload]);

  useEffect(() => {
    const pronto = aula?.status === "CONCLUIDA";
    onPlanReady(pronto);
    if (!aula) return;
    if (aula.validada_em) setValidada(true);
    const vinculo = lerVinculo(classroom.id);
    if (vinculo && vinculo.turmaId === turma?.id) {
      salvarVinculo(classroom.id, {
        ...vinculo,
        aulaId: aula.id,
        planoGerado: pronto,
      });
    }
  }, [aula?.id, aula?.status, aula?.validada_em, classroom.id, onPlanReady, turma?.id]);

  const iniciar = (id: string) => {
    setAulaId(id);
    setValidada(false);
    setErro(null);
    setErroAjustes(null);
    const vinculo = lerVinculo(classroom.id);
    if (vinculo) salvarVinculo(classroom.id, { ...vinculo, aulaId: id });
  };

  const usarNaAvaliacao = async () => {
    if (!aula || !turma) return;
    setUsando(true);
    setErro(null);
    try {
      const material = await criarMaterialAvaliacao(aula.id);
      if (aula.remanejamento && layout) {
        const posicoes = Object.fromEntries(
          Object.entries(aula.remanejamento.layout_depois).filter(
            ([, pos]) =>
              pos.col >= 0 &&
              pos.col < turma.sala.grade.cols &&
              pos.fila >= 0 &&
              pos.fila < turma.sala.grade.filas,
          ),
        );
        const novos = placementsDoRemanejamento(
          placements,
          students,
          posicoes,
          turma.sala,
        );
        const salvo = await saveLayout(
          classroom.id,
          toRoomMap(canvas, novos, layout.room_map),
        );
        onLayout(salvo);
        try {
          const atualizada = await atualizarSalaTurma(turma.id, {
            sala: turma.sala,
            posicoes_alunos: posicoes,
          });
          setTurma(atualizada.turma);
        } catch {
          // O mapa da tela já foi aplicado; a avaliação pode seguir.
        }
      }
      onLesson(material.lesson.id);
      onGoEvaluate();
      push(
        "Plano pronto na Avaliação da aula. O mapa da sala foi atualizado.",
        "success",
      );
    } catch (falha) {
      const mensagem = mensagemErro(falha);
      setErro(mensagem);
      push(mensagem, "danger");
    } finally {
      setUsando(false);
    }
  };

  const baixarPdf = async () => {
    if (!aula) return;
    setBaixandoPdf(true);
    try {
      downloadBlob(`plano-${aula.id}.pdf`, await baixarPlanoPdf(aula.id));
    } catch (falha) {
      setErro(mensagemErro(falha));
    } finally {
      setBaixandoPdf(false);
    }
  };

  const validar = async () => {
    if (!aula) return;
    setValidando(true);
    try {
      await validarPlano(aula.id);
      setValidada(true);
      push("Plano validado. A versão fica registrada.", "success");
    } catch (falha) {
      setErro(mensagemErro(falha));
    } finally {
      setValidando(false);
    }
  };

  const revisar = async () => {
    if (!aula || ajustes.trim().length < 3) return;
    setPedindo(true);
    setErroAjustes(null);
    try {
      const revisao = await pedirAjustes(aula.id, ajustes.trim());
      setAjustes("");
      iniciar(revisao.aula_id);
      push("Nova versão em geração com os ajustes pedidos.", "info");
    } catch (falha) {
      setErroAjustes(mensagemErro(falha));
    } finally {
      setPedindo(false);
    }
  };

  const emAndamento = Boolean(
    aula && aula.status !== "CONCLUIDA" && aula.status !== "FALHOU",
  );

  return (
    <div className="space-y-8">
      <section className="surface" aria-labelledby="plano-dados-titulo">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 id="plano-dados-titulo" className="text-lg">
              Criar plano de aula
            </h2>
            <p className="mt-1 max-w-2xl text-ink-soft">
              Os dados da turma vêm de Contexto da sala e Alunos. Aqui você
              informa só o que muda nesta aula.
            </p>
          </div>
          <Badge tone="info">{students.length} aluno(s) com ficha</Badge>
        </div>

        <dl className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <dt className="text-sm text-ink-soft">Série</dt>
            <dd className="font-bold">{classroom.grade_level}</dd>
          </div>
          <div>
            <dt className="text-sm text-ink-soft">Duração</dt>
            <dd className="font-bold">
              {Math.min(200, Math.max(20, classroom.duration_minutes))} min
            </dd>
          </div>
          <div>
            <dt className="text-sm text-ink-soft">Carteiras no mapa</dt>
            <dd className="font-bold">
              {Math.max(2, canvas.features.rows)} × {Math.max(2, canvas.features.cols)}
            </dd>
          </div>
          <div>
            <dt className="text-sm text-ink-soft">Recursos</dt>
            <dd className="font-bold">
              {recursos.map((recurso) => RECURSO_ORQ_ROTULOS[recurso]).join(", ")}
            </dd>
          </div>
        </dl>

        <div className="mt-4 flex flex-wrap gap-3">
          <Button variant="secondary" size="sm" onClick={onGoSala}>
            Revisar contexto da sala
          </Button>
          <Button variant="secondary" size="sm" onClick={onGoAlunos}>
            Revisar alunos
          </Button>
        </div>
        {students.length > 12 ? (
          <p className="mt-3 text-xs text-ink-soft">
            Os 12 primeiros alunos com ficha entram com especificidade; o
            restante conta como turma geral.
          </p>
        ) : null}
      </section>

      {erro ? (
        <p role="alert" className="notice notice-error">
          {erro}
        </p>
      ) : null}

      {carregando ? (
        <p className="text-ink-soft" aria-live="polite">
          Preparando o plano com os dados da turma…
        </p>
      ) : null}

      {!carregando && !turma && status && !status.deepseek_ativo ? (
        <div className="notice notice-warn space-y-3">
          <p className="font-bold">
            A criação do plano usa o DeepSeek e a chave não está configurada no
            backend.
          </p>
          <p>
            Você ainda pode avaliar um PDF seu na etapa{" "}
            <strong>Avaliação da aula</strong>.
          </p>
          <Button variant="secondary" onClick={onGoEvaluate}>
            Ir para a Avaliação da aula
          </Button>
        </div>
      ) : null}

      {!carregando && !turma && !status ? (
        <p className="notice notice-error">
          Não foi possível consultar o motor de orquestração. Confira a conexão
          e tente de novo.
        </p>
      ) : null}

      {turma ? (
        <>
          <FormularioNovaAula
            turma={turma}
            nomesLocais={nomes}
            emExecucao={emAndamento}
            onIniciada={iniciar}
            disciplinaInicial={classroom.subject}
          />

          {aulaId && !aula ? (
            <p className="text-ink-soft" aria-live="polite">
              Retomando a geração do plano…
            </p>
          ) : null}

          {aula?.status === "FALHOU" ? (
            <p role="alert" className="notice notice-error">
              A geração falhou: {aula.erro ?? "tente de novo em instantes."}
            </p>
          ) : null}

          {aula?.status === "CONCLUIDA" ? (
            <section className="surface space-y-4" aria-labelledby="plano-pronto">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h2 id="plano-pronto" className="text-lg">
                    Plano pronto para esta sala
                  </h2>
                  <p className="mt-1 max-w-2xl text-ink-soft">
                    {aula.juiz?.plano.objetivo ??
                      "O plano foi gerado com as adaptações da turma."}
                  </p>
                </div>
                <Badge tone={validada ? "success" : "info"}>
                  {validada ? "Plano validado" : "Aguardando sua conferência"}
                </Badge>
              </div>

              <dl className="grid gap-3 sm:grid-cols-3">
                <div>
                  <dt className="text-sm text-ink-soft">Etapas</dt>
                  <dd className="font-bold">
                    {aula.juiz?.plano.etapas.length ?? 0}
                  </dd>
                </div>
                <div>
                  <dt className="text-sm text-ink-soft">Lâminas</dt>
                  <dd className="font-bold">
                    {aula.documento_slides?.laminas.length ?? 0}
                  </dd>
                </div>
                <div>
                  <dt className="text-sm text-ink-soft">Assentos ajustados</dt>
                  <dd className="font-bold">
                    {aula.remanejamento?.aceitos.length ?? 0}
                  </dd>
                </div>
              </dl>

              <div className="flex flex-wrap gap-3">
                <Button
                  size="lg"
                  isLoading={usando}
                  onClick={() => void usarNaAvaliacao()}
                  icon={<ArrowRight aria-hidden="true" className="h-5 w-5" />}
                >
                  Usar este plano na avaliação
                </Button>
                <Button
                  variant="secondary"
                  isLoading={baixandoPdf}
                  onClick={() => void baixarPdf()}
                  icon={<Download aria-hidden="true" className="h-4 w-4" />}
                >
                  Baixar PDF do plano
                </Button>
                <Button
                  variant="secondary"
                  isLoading={validando}
                  onClick={() => void validar()}
                  icon={<Check aria-hidden="true" className="h-4 w-4" />}
                >
                  {validada ? "Plano validado" : "Validar plano"}
                </Button>
              </div>

              {aula.remanejamento ? (
                <p className="text-sm text-ink-soft">
                  O mapa da sala será atualizado com{" "}
                  {aula.remanejamento.aceitos.length} ajuste(s) de assento ao
                  usar na avaliação.
                </p>
              ) : null}

              <details className="border-t border-line pt-4">
                <summary className="cursor-pointer font-bold">
                  Pedir ajustes ao plano
                </summary>
                <p className="mt-2 text-sm text-ink-soft">
                  Descreva o que deve mudar. Uma nova versão é gerada a partir
                  desta.
                </p>
                <textarea
                  rows={3}
                  value={ajustes}
                  onChange={(event) => setAjustes(event.target.value)}
                  className="field mt-2"
                  placeholder="Ex.: mais tempo de prática em duplas e menos cópia do quadro."
                />
                {erroAjustes ? (
                  <p role="alert" className="notice notice-error mt-2">
                    {erroAjustes}
                  </p>
                ) : null}
                <Button
                  className="mt-3"
                  variant="secondary"
                  isLoading={pedindo}
                  disabled={ajustes.trim().length < 3}
                  onClick={() => void revisar()}
                >
                  Gerar nova versão
                </Button>
              </details>
            </section>
          ) : null}

          {aula ? (
            <PainelOrquestracaoAoVivo
              turma={turma}
              aula={aula}
              conectado={conectado}
              nomesLocais={nomes}
            />
          ) : null}
        </>
      ) : null}
    </div>
  );
}
