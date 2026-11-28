# Simulador Agêntico de Sala de Aula

Uma jornada de 2 minutos para o professor testar a aula antes da aula. O sistema pseudonimiza a prova e as observações localmente, extrai lacunas com evidência, executa um roleplay multi-agente da turma e devolve um plano slide a slide validado contra os recursos reais da sala.

**Modo demonstração:** `LLM_PROVIDER=mock` roda a jornada inteira offline, sem chave e sem chamada externa.

## Stack

- **Backend:** FastAPI + Pydantic v2 + SQLite (`aiosqlite`), SSE, jobs em `asyncio`.
- **Frontend:** Next.js 15 (App Router) + React 19 + TypeScript + Tailwind + Lucide.
- **Privacidade:** Privacy Gate local com regex, regras contextuais e canários de CI.
- **IA:** provider abstrato. No hackathon, o mock determinístico é o provider completo.

## Rodar localmente

Requisitos: Python 3.11+, Node 20.9+, npm, Bash e Make.

```sh
make install
LLM_PROVIDER=mock make dev
```

Abra http://localhost:3000. A API fica em http://localhost:8000, o health em http://localhost:8000/health e o Swagger em http://localhost:8000/docs.

O `make dev` limpa `frontend/.next` antes de subir o Next, para evitar CSS stale de um build anterior. Para apontar o frontend para outra porta de API:

```sh
NEXT_PUBLIC_API_URL=http://127.0.0.1:8001 npm run dev --prefix frontend -- -H 127.0.0.1 -p 3001
```

### Docker

```sh
docker compose up --build
```

Backend em `:8000`, frontend em `:3000`, dados em `./data`. O compose usa `LLM_PROVIDER=mock` e o healthcheck do backend.

No mock, `MOCK_LATENCY_MS` define uma espera sintética por agente para o progresso SSE ficar visível. `make dev` e o compose usam 700 ms; com 0 a simulação responde na hora.

## Jornada da tela

1. **A. Contexto da sala** — alterne entre `Cenário A — Escola Sem Recursos` (`cls_restrita`) e `Cenário B — Escola Equipada` (`cls_completa`). Duração, lotação, ruído, recursos e assistente podem ser ajustados; o fingerprint e as constraints mudam no backend.
2. **B. Gêmeo digital + Privacy Gate** — os três perfis compartilhados entram selecionados. Adicione um aluno fictício, veja o diff lado a lado com máscaras e tokens, confirme a revisão e receba o `GapMapCard` com evidência `Q3`/`Q4`.
3. **C. Aula e execução** — arraste um PDF (15 MB/25 páginas) ou use a aula exemplo de Matemática com 6 slides. O CTA só libera com sala + aluno + aula. O progresso vem do SSE real, com estágios, agentes, latência, falha parcial e cancelamento.
4. **D. Resultado acionável** — mapa de bloqueios slide a slide, plano consolidado cronometrado, PEI vivo e telemetria. Alterne a sala no Bloco A para comparar com `full` ou `judge_only`.

A URL guarda `?classroom=...&lesson=...`. Recarregar mantém sala e aula; o resultado simulado não é persistido na URL.

## API principal

| Etapa | Requisição |
| :--- | :--- |
| Listar/criar/editar sala | `GET/POST /api/classrooms`, `PUT /api/classrooms/{id}` |
| Preview de privacidade | `POST /api/students/preview-privacy` (multipart) |
| Criar aluno | `POST /api/students` (multipart, `Idempotency-Key`) |
| Upload de aula | `POST /api/lessons/upload` (multipart) |
| Simular | `POST /api/simulations/run` (`Idempotency-Key`) |
| Acompanhar | `GET /api/simulations/{id}/events` (SSE) |
| Resultado | `GET /api/simulations/{id}` |
| Comparar | `POST /api/simulations/switch-context` (`full`/`judge_only`) |
| Exportar | `GET /api/simulations/{id}/export.md` e `.json` |
| Operação | `GET /health`, `GET /metrics` |

Erros seguem o envelope `ApiError` com `code`, `message` em pt-BR, `request_id` e `retryable`. Limites: 60 req/min por IP e 10 uploads/min; excedeu, recebe `429 RATE_LIMITED`.

## Privacidade

- Nenhum texto cru de aluno, prova ou observação é enviado ao provider; somente `sanitized_text`.
- `masked_preview` de `PERSON` mostra no máximo duas letras por palavra (`Ma*** Co*** Li***`). Os demais tipos usam `***`.
- `masked_text` é o texto de entrada com os spans mascarados, usado no diff do frontend. Ele não é persistido na auditoria.
- Canários de `fixtures/pii_canaries.json` são varridos em testes, logs, banco, payload e exportações.
- A revisão humana bloqueia o envio quando há risco residual; material importado exige confirmação explícita.
- Material do aluno e material didático têm regras diferentes: na prova e na observação, todo nome desconhecido é mascarado; na aula, títulos e conceitos permanecem e personagens viram `[PESSOA_n]`.
- Tags que imitam instruções de sistema são neutralizadas na ingestão. Texto com formato de instrução é tratado como dado e não aparece nos campos de decisão do plano.

## Testes e avaliação

```sh
make test       # pytest + typecheck TypeScript
make eval       # relatório em outputs/eval_report.md
make demo       # jornada de API completa em mock
```

O relatório de avaliação cobre schema, constraints, grounding, cobertura de páginas, gap recall, falsos bloqueios, latência, custo e canários.

## Observabilidade

- Logs JSON com `request_id`, `simulation_id`, status e latência; chaves sensíveis viram `[REDACTED]`.
- `GET /metrics` expõe contadores, histogramas (p50/p95) e gauge de conexões SSE.
- `GET /health` verifica SQLite, Privacy Gate e provider.
- Jobs órfãos no restart são marcados `FAILED`; cada falha carrega `code`, `message` e `retryable`.

## Estrutura

```text
backend/app/        API, schemas, privacy_gate, agents, db, observability
frontend/src/       app (shell), components (classroom/students/simulation/ui), lib
fixtures/           PDFs e JSONs fictícios + canários
scripts/            fixtures, demo, eval, geração de tipos
specs/              fonte da verdade do produto
outputs/            eval_report.md
```

O seed traz `cls_restrita`, `cls_completa`, três alunos globais e `les_demo_mat`. Alunos criados ao vivo pertencem à sala de origem; presets são compartilhados.

## Time

- arthlz — integração, backend e frontend.
- Demais integrantes: preencher nome/contato antes da submissão.

## Limites declarados

Sem autenticação, multi-tenant, OCR de manuscrito, NER `lg`, redação de imagem, editor de slides ou app mobile. O mock não mede qualidade semântica real; `helpfulness` exige revisão humana. Antes de piloto com dados reais: DPA, DPIA, base legal e retenção.
