"""Roda o pipeline completo pelo terminal com um caso de teste e salva a execução em out/runs/.

Exemplos:
  .venv/bin/python scripts/smoke_test.py                       # caso equacoes_7ano, 2 rodadas
  .venv/bin/python scripts/smoke_test.py --falhar ALUNO_02      # derruba um agente de propósito
  .venv/bin/python scripts/smoke_test.py --alunos ALUNO_01 --rodadas 1
  .venv/bin/python scripts/smoke_test.py --juiz-modelo anthropic/claude-sonnet-5.5
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from motor.config import CASOS, Config
from motor.llm import LLM, VazamentoDados
from motor.pipeline import Opcoes, Orquestrador
from motor.relatorio import imprimir_mensagem, imprimir_run
from motor.schemas import EntradaProfessor, LeituraSala
from motor.verificacao import verificar


def comparar_leitura(lida: LeituraSala, ref: LeituraSala) -> list[str]:
    """Confere a leitura da imagem contra a transcrição manual do caso."""
    estrutura = lambda e: (e.tipo, e.parede, e.trecho, e.ruido)
    marcadores = lambda l: {m.marcador.upper(): m.posicao for m in l.marcadores}
    difs = []
    if lida.grade != ref.grade:
        difs.append(f"grade {lida.grade.cols}x{lida.grade.filas} (esperado {ref.grade.cols}x{ref.grade.filas})")
    if (a := sorted(map(estrutura, lida.estruturas))) != (b := sorted(map(estrutura, ref.estruturas))):
        difs.append(f"estruturas {a} (esperado {b})")
    if lida.ancora != ref.ancora:
        difs.append(f"âncora {lida.ancora} (esperado {ref.ancora})")
    if (a := marcadores(lida)) != (b := marcadores(ref)):
        difs.append(f"marcadores { {k: str(v) for k, v in a.items()} } (esperado { {k: str(v) for k, v in b.items()} })")
    return difs


async def principal(args) -> int:
    cfg = Config()
    if args.juiz_modelo:
        cfg = cfg.model_copy(update={"judge_model": args.juiz_modelo})
    if not cfg.llm_api_key:
        print("Defina LLM_API_KEY em pei-sandbox/.env (modelo em .env.example).", file=sys.stderr)
        return 2
    pasta = CASOS / args.caso
    entrada = EntradaProfessor.model_validate_json((pasta / "entrada.json").read_text(encoding="utf-8"))
    oraculo_arq = pasta / "verificacao.json"
    oraculo = json.loads(oraculo_arq.read_text(encoding="utf-8")) if oraculo_arq.exists() else {}
    opcoes = Opcoes(
        rodadas=args.rodadas,
        sem_imagem=args.sem_imagem,
        alunos=set(args.alunos.split(",")) if args.alunos else None,
        forcar_falha=set(filter(None, args.falhar.split(","))),
    )
    llm = LLM(cfg, usar_cache=not args.sem_cache)
    if not args.silencioso:
        print(f"Caso {args.caso} · rápido {cfg.fast_model} · juiz {cfg.judge_model} · rodadas {args.rodadas}\n")
    try:
        run = await Orquestrador(cfg, llm, None if args.silencioso else imprimir_mensagem).executar(entrada, pasta, opcoes)
    except VazamentoDados as e:
        print(f"\nExecução abortada antes de enviar dados: {e}", file=sys.stderr)
        return 3

    ref_arq = pasta / "sala_referencia.json"
    if run.sala.origem_layout == "foto" and ref_arq.exists():
        difs = comparar_leitura(run.leitura_sala, LeituraSala.model_validate_json(ref_arq.read_text(encoding="utf-8")))
        run.avisos.append("Visão confere com a transcrição manual da sala." if not difs else
                          "Visão diverge da transcrição manual: " + "; ".join(difs))
    if oraculo and not args.sem_verificacao and run.juiz:
        run.verificacao = await verificar(llm, run, oraculo)
        run.chamadas = llm.chamadas

    imprimir_run(run, oraculo)
    destino = cfg.out_dir / "runs" / f"{run.run_id}.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(run.model_dump_json(indent=2), encoding="utf-8")
    print(f"\nExecução salva em {destino.relative_to(Path.cwd()) if destino.is_relative_to(Path.cwd()) else destino}")
    return 0 if run.juiz else 1


def main() -> None:
    ap = argparse.ArgumentParser(description="Smoke test do motor agêntico (Orquestrador-Juiz + agentes).")
    ap.add_argument("--caso", default="equacoes_7ano", help="pasta em data/casos/")
    ap.add_argument("--rodadas", type=int, choices=(1, 2), default=2, help="2 inclui a réplica entre agentes")
    ap.add_argument("--alunos", help="subconjunto de pseudônimos, ex.: ALUNO_01,ALUNO_03")
    ap.add_argument("--falhar", default="", help="força falha de agentes, ex.: ALUNO_02 ou r1:TURMA")
    ap.add_argument("--sem-imagem", action="store_true", help="ignora as imagens e usa só a descrição da sala")
    ap.add_argument("--sem-cache", action="store_true", help="refaz Estruturador, Visão e Planejador")
    ap.add_argument("--sem-verificacao", action="store_true", help="pula a auditoria por persona")
    ap.add_argument("--juiz-modelo", help="troca o modelo do Orquestrador-Juiz só nesta execução")
    ap.add_argument("--silencioso", action="store_true", help="não mostra a troca de mensagens ao vivo")
    sys.exit(asyncio.run(principal(ap.parse_args())))


if __name__ == "__main__":
    main()
