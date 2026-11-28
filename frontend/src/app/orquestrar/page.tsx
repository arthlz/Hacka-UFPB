"use client";

import { Plus } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { SiteHeader } from "../../components/SiteHeader";
import { ChecklistEntradas } from "../../components/orquestracao/ChecklistEntradas";
import { ConfiguradorTurmaSala } from "../../components/orquestracao/ConfiguradorTurmaSala";
import { FormularioNovaAula } from "../../components/orquestracao/FormularioNovaAula";
import { PainelOrquestracaoAoVivo } from "../../components/orquestracao/PainelOrquestracaoAoVivo";
import { Badge } from "../../components/ui/Badge";
import { Button } from "../../components/ui/Button";
import { lerNomesTurma } from "../../lib/cofreNomes";
import {
  listarAulasOrquestradas,
  listarTurmasOrquestradas,
  obterStatusOrquestracao,
  useAulaOrquestradaStream,
  type AulaOrquestrada,
  type StatusOrquestracao,
  type TurmaOrquestrada,
} from "../../lib/orquestracaoApi";

export default function OrquestrarPage() {
  const [statusMotor, setStatusMotor] = useState<StatusOrquestracao | null>(null);
  const [turmas, setTurmas] = useState<TurmaOrquestrada[]>([]);
  const [turmaAtiva, setTurmaAtiva] = useState<TurmaOrquestrada | null>(null);
  const [criandoNovaTurma, setCriandoNovaTurma] = useState(false);
  const [historicoAulas, setHistoricoAulas] = useState<AulaOrquestrada[]>([]);
  const [aulaIdAtiva, setAulaIdAtiva] = useState<string | null>(null);
  const [nomesLocais, setNomesLocais] = useState<Record<string, string>>({});

  const { aula, conectado } = useAulaOrquestradaStream(aulaIdAtiva);

  const carregarInicial = useCallback(async () => {
    try {
      const [st, lista] = await Promise.all([
        obterStatusOrquestracao(),
        listarTurmasOrquestradas(),
      ]);
      setStatusMotor(st);
      setTurmas(lista.items);
      if (lista.items.length > 0) {
        setTurmaAtiva((atual) => atual ?? lista.items[0]);
        setCriandoNovaTurma(false);
      } else {
        setCriandoNovaTurma(true);
      }
    } catch {
      setCriandoNovaTurma(true);
    }
  }, []);

  useEffect(() => {
    void carregarInicial();
  }, [carregarInicial]);

  useEffect(() => {
    if (!turmaAtiva) {
      setNomesLocais({});
      setHistoricoAulas([]);
      return;
    }
    setNomesLocais(lerNomesTurma(turmaAtiva.id));
    listarAulasOrquestradas(turmaAtiva.id)
      .then((res) => {
        setHistoricoAulas(res.items);
        setAulaIdAtiva((atual) => atual ?? res.items[0]?.id ?? null);
      })
      .catch(() => setHistoricoAulas([]));
  }, [turmaAtiva]);

  const emExecucao = Boolean(
    aula && aula.status !== "CONCLUIDA" && aula.status !== "FALHOU",
  );

  return (
    <>
      <SiteHeader variant="app" />
      <main
        id="conteudo"
        tabIndex={-1}
        className="mx-auto max-w-6xl space-y-8 px-4 pb-20 pt-8 outline-none sm:px-6"
      >
        <div className="flex flex-wrap items-start justify-between gap-4 print:hidden">
          <div>
            <h1 className="text-2xl sm:text-3xl">
              Orquestração Multiagente da Sala de Aula
            </h1>
            <p className="mt-2 max-w-3xl text-ink-soft">
              Cadastre a turma, confirme as cadeiras lidas nas fotos da sala e descreva os alunos uma única vez. A cada aula, informe a disciplina, o assunto e (se quiser) o capítulo base do livro para acompanhar os agentes, o mapa de assentos e o documento base de slides em ação.
            </p>
          </div>
          {statusMotor ? (
            <Badge tone={statusMotor.deepseek_ativo ? "success" : "danger"}>
              {statusMotor.deepseek_ativo
                ? "DeepSeek V4.1 Flash ativo em todos os agentes"
                : "Chave OpenRouter ausente no backend"}
            </Badge>
          ) : null}
        </div>

        <ChecklistEntradas turma={turmaAtiva} aulaIniciada={Boolean(aulaIdAtiva)} />

        {/* Seletor de turmas salvas ou botão Nova Turma */}
        {turmas.length > 0 ? (
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-card border border-line bg-sheet p-4 print:hidden">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-sm font-bold text-ink-soft">Turmas salvas:</span>
              {turmas.map((t) => (
                <Button
                  key={t.id}
                  size="sm"
                  variant={
                    !criandoNovaTurma && turmaAtiva?.id === t.id
                      ? "primary"
                      : "secondary"
                  }
                  onClick={() => {
                    setCriandoNovaTurma(false);
                    setTurmaAtiva(t);
                    setAulaIdAtiva(null);
                  }}
                >
                  {t.nome} ({t.sala.total_cadeiras} cadeiras · {t.alunos.length} esp.)
                </Button>
              ))}
            </div>
            <Button
              size="sm"
              variant={criandoNovaTurma ? "primary" : "ghost"}
              onClick={() => setCriandoNovaTurma((v) => !v)}
              icon={<Plus aria-hidden="true" className="h-4 w-4" />}
            >
              {criandoNovaTurma ? "Fechar cadastro" : "Cadastrar outra turma"}
            </Button>
          </div>
        ) : null}

        {criandoNovaTurma ? (
          <ConfiguradorTurmaSala
            onTurmaCriada={(nova) => {
              setTurmas((prev) => [nova, ...prev]);
              setTurmaAtiva(nova);
              setNomesLocais(lerNomesTurma(nova.id));
              setCriandoNovaTurma(false);
              setAulaIdAtiva(null);
            }}
          />
        ) : turmaAtiva ? (
          <div className="space-y-8">
            <div className="print:hidden">
              <FormularioNovaAula
                turma={turmaAtiva}
                nomesLocais={nomesLocais}
                emExecucao={emExecucao}
                onIniciada={(novoId) => setAulaIdAtiva(novoId)}
              />
            </div>

            {historicoAulas.length > 1 ? (
              <div className="flex flex-wrap items-center gap-2 print:hidden">
                <span className="text-xs font-bold text-ink-soft">
                  Aulas geradas para esta turma:
                </span>
                {historicoAulas.map((h) => (
                  <Button
                    key={h.id}
                    size="sm"
                    variant={aulaIdAtiva === h.id ? "primary" : "secondary"}
                    onClick={() => setAulaIdAtiva(h.id)}
                  >
                    {h.disciplina}: {h.assunto}
                  </Button>
                ))}
              </div>
            ) : null}

            {aula ? (
              <PainelOrquestracaoAoVivo
                turma={turmaAtiva}
                aula={aula}
                conectado={conectado}
                nomesLocais={nomesLocais}
              />
            ) : null}
          </div>
        ) : null}
      </main>
    </>
  );
}
