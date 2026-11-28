# Verificação final — Gate 3

Data: 2026-11-28. Modo `LLM_PROVIDER=mock`, sem chamada externa. Números atualizados para o estado atual da `main`; a orquestração real (`/orquestrar`, DeepSeek via OpenRouter) exige `LLM_API_KEY` e não é coberta neste gate mock.

## Comandos

| Comando | Resultado |
| :--- | :--- |
| `.venv/bin/python -m pytest -q backend/tests` | **235 passed** |
| `make test` | inclui também `pei-sandbox` (26 passed), `ruff`, typecheck e Vitest (21 passed) |
| `npm run typecheck --prefix frontend` | passou |
| `npm run build --prefix frontend` | passou; `/` com 132 kB de First Load JS |
| `LLM_PROVIDER=mock make demo` | exit 0 (executado com `API_URL=http://127.0.0.1:8001` neste ambiente) |
| `docker compose build` | backend e frontend construídos |
| backend container `:8100` | `/health`, `/metrics`, `/api/classrooms` OK |
| frontend container `:3100` | HTML e CSS OK |

A porta 8000 deste ambiente está ocupada por um processo externo ao repositório e sem os endpoints novos. Por isso a verificação runtime usou API em 8001 e Next em 3001, com `NEXT_PUBLIC_API_URL`.

## Jornada manual

1. Sala restrita, aula exemplo carregada.
2. Aluno fictício adicionado pelo wizard: perfil + observação com PII fictícia + prova de exemplo.
3. Diff mostrou `Ma*** Co*** Li***` e tokens; o nome e o CPF crus **não** apareceram no DOM.
4. Revisão marcada; `GapMapCard` exibiu `Q3`/`Q4`.
5. Simulação A completou com risco ALTO, monólogo, critério de sucesso e fallback.
6. Troca para Cenário B exibiu o banner de reavaliação.
7. `judge_only` completou, mostrou o banner de feedback reaproveitado e passou a usar projetor.
8. Tempo da jornada automatizada de ponta a ponta: **3,3 s**.
9. Com `MOCK_LATENCY_MS=700` (padrão do `make dev`), o progresso passa por `SIMULATING_PARALLEL → JUDGING_CONSTRAINTS → COMPLETED` e a simulação termina em **2,4 s**, com os estágios visíveis.

## Privacidade

Varredura de canários em:

- log da API;
- log do Next;
- saída de `make demo`;
- saída e relatório do `scripts/eval.py`;
- dump completo do SQLite.

Resultado: **0 ocorrências**.

O teste E2E também varre respostas, payloads capturados, banco e `caplog`. O relatório de avaliação confirma `canary_leak_count = 0`.

## Teclado

- `Tab` percorreu skip link, navegação, controles da sala e alcançou o Cenário B em 7 paradas.
- `Enter` no Cenário B mudou a sala e atualizou a query string.
- `Tab` alcançou “Adicionar aluno”; `Enter` abriu o modal; `Esc` fechou e devolveu o foco.
- `Tab` alcançou o CTA “Simular aula no gêmeo digital”.

## Estado final do banco

Após a limpeza de artefatos de teste:

- 2 salas;
- 3 alunos preset;
- 1 aula (`les_demo_mat`);
- 0 simulações.

## Pendências conhecidas

- Nomes completos do time no README são placeholder.
- A URL guarda sala e aula, não `simulation_id`; recarregar perde o resultado.
- O golden set completo da Spec 05 (15–20 casos) segue como roadmap; o relatório cobre 6 simulações.
