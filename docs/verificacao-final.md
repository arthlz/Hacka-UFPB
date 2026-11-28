# Verificação final — Gate 3

Data: 2026-11-28. Modo `LLM_PROVIDER=mock`, sem chamada externa. Os comandos, o build e a varredura de canários foram refeitos na `main` já com a entrada por conta e o nome Isaila. A jornada manual e o teste de teclado são da jornada anterior e não foram refeitos (ver cada seção). A orquestração real (`/orquestrar`, DeepSeek via OpenRouter) exige `LLM_API_KEY` e não é coberta neste gate mock.

## Comandos

| Comando | Resultado |
| :--- | :--- |
| `.venv/bin/python -m pytest -q backend/tests` | **247 passed** |
| `(cd pei-sandbox && ../.venv/bin/python -m pytest -q tests)` | **26 passed** |
| `.venv/bin/ruff check backend scripts pei-sandbox` | sem apontamentos |
| `npm run typecheck --prefix frontend` | passou |
| `npm test --prefix frontend` | Vitest, **21 passed** |
| `npm run build --prefix frontend` | passou; First Load JS de 123 kB em `/` e 160 kB em `/planejar` |
| `API_URL=http://127.0.0.1:8011 .venv/bin/python scripts/demo.py` (o que `make demo` roda) | exit 0 |
| `docker compose build` e os dois containers | não refeitos nesta revisão; o último resultado, anterior à entrada por conta, foi backend e frontend construídos e respondendo |

Os cinco primeiros são os passos do `make test`, rodados um a um.

A verificação runtime usou a API na porta 8011 com `DATABASE_PATH` temporário e `MOCK_LATENCY_MS=700`, para não tocar no banco de desenvolvimento. Nessa configuração cada simulação do roteiro terminou em cerca de 1,6 s, passando por `SIMULATING_PARALLEL → JUDGING_CONSTRAINTS → COMPLETED`.

## Site publicado

<https://isaila.vercel.app/> respondeu com a página inicial do Isaila. A API que ele usa, no Render, devolveu `/health` com `status=ok` e `llm_provider=mock` e liberou esse domínio no CORS. Nessa consulta a API estava sem `LLM_API_KEY` e sem o transcritor de voz: no site publicado, `/orquestrar` e o relato falado ficam indisponíveis, e o resto roda em modo demonstração. A jornada pela tela publicada não foi percorrida.

## Jornada manual

Registro da jornada anterior, de uma tela só com quatro blocos. Os rótulos mudaram desde então (ver `docs/guia-submissao-aula.md`) e a jornada não foi refeita na área de trabalho por turma nem com a tela de entrar.

1. Sala restrita, aula exemplo carregada.
2. Aluno fictício adicionado pelo wizard: perfil + observação com PII fictícia + prova de exemplo.
3. Diff mostrou `Ma*** Co*** Li***` e tokens; o nome e o CPF crus **não** apareceram no DOM.
4. Revisão marcada; `GapMapCard` exibiu `Q3`/`Q4`.
5. Simulação A completou com risco ALTO, monólogo, critério de sucesso e fallback.
6. Troca para Cenário B exibiu o banner de reavaliação.
7. `judge_only` completou, mostrou o banner de feedback reaproveitado e passou a usar projetor.
8. Tempo da jornada automatizada de ponta a ponta: **3,3 s**.

## Privacidade

Varredura dos 16 canários de `fixtures/pii_canaries.json`, refeita nesta revisão em:

- log da API;
- saída de `scripts/demo.py`;
- dump completo do SQLite depois do roteiro.

Resultado: **0 ocorrências**, com um texto de controle confirmando que a varredura encontra um canário quando ele existe.

O log do Next e a saída de `scripts/eval.py` não foram varridos de novo nesta revisão; o relatório versionado em `outputs/eval_report.md` registra `canary_leak_count = 0`. O teste E2E também varre respostas, payloads capturados, banco e `caplog`.

## Teclado

Registro da jornada anterior; não refeito na tela atual.

- `Tab` percorreu skip link, navegação, controles da sala e alcançou o Cenário B em 7 paradas.
- `Enter` no Cenário B mudou a sala e atualizou a query string.
- `Tab` alcançou “Adicionar aluno”; `Enter` abriu o modal; `Esc` fechou e devolveu o foco.
- `Tab` alcançou o CTA “Simular aula no gêmeo digital”.

## Estado do banco

A verificação usou um banco temporário, apagado ao fim. Depois do roteiro ele tinha:

- 2 salas;
- 4 alunos: os 3 de exemplo e o que o roteiro cadastra;
- 2 aulas: `les_demo_mat` e a que o roteiro envia;
- 2 simulações;
- nenhuma conta.

Antes da demo ao vivo, o banco de desenvolvimento deve ficar sem simulações de teste (ver `docs/roteiro-demo.md`).

## Pendências conhecidas

- A jornada manual, o teste de teclado e os containers precisam ser refeitos na tela atual.
- A URL guarda sala e aula, não `simulation_id`; recarregar perde o resultado.
- O golden set completo da Spec 05 (15–20 casos) segue como roadmap; o relatório cobre 6 simulações.
