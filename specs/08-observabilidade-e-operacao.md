# Spec 08 — Observabilidade, Operação e Runbook da Demo

> **Diretório:** `backend/app/observability/` + `docker-compose.yml`
> **Objetivo:** saber o que está acontecendo em 10 segundos, não vazar PII nos logs e nunca perder a demo por causa de um detalhe operacional.

---

## 1. Princípios

1. **Log é dado sensível.** Nenhum texto de aluno, prova ou observação entra em log.
2. **Tudo tem `request_id` e `simulation_id`.** Correlação sem conteúdo.
3. **Métrica antes de dashboard.** No MVP, `/metrics` em memória basta.
4. **Falha é observável.** Todo `FAILED` carrega `code`, `stage` e `retryable`.
5. **Demo tem runbook.** O que fazer quando algo cai, em ordem.

---

## 2. Logs estruturados

Formato JSON, uma linha por evento:

```json
{
  "ts": "2026-11-28T14:03:00.123Z",
  "level": "info",
  "event": "simulation.status_changed",
  "request_id": "req_01H...",
  "simulation_id": "sim_01H...",
  "status": "SIMULATING_PARALLEL",
  "progress_pct": 30,
  "duration_ms": 12.4
}
```

### 2.1 Campos proibidos

Nunca logar: `teacher_observations`, `sanitized_text`, `pages_json`, `judge_output_json`, `token_map`, nome de arquivo original, headers de autorização, corpo multipart.

### 2.2 Redaction

- Logger com lista de chaves sensíveis → `"[REDACTED]"`.
- Teste automatizado varre os logs com os canários da Spec 05.
- Em `DEBUG`, o desenvolvedor precisa de flag explícita (`ALLOW_SENSITIVE_LOGS=true`) que **não** existe no ambiente de demo.

---

## 3. Métricas

| Métrica | Tipo | Uso |
| :--- | :--- | :--- |
| `privacy_gate_latency_ms` | histograma | p50/p95 por modo |
| `privacy_entities_removed_total` | contador por tipo | volume de PII tratada |
| `privacy_human_review_total` | contador | qualidade do scrub |
| `llm_call_latency_ms` | histograma por tier | saúde do provedor |
| `llm_tokens_total` | contador por tier | custo |
| `llm_cost_usd_total` | contador | orçamento |
| `llm_fallback_total` | contador | instabilidade |
| `constraint_violations_total` | contador por rule_id | qualidade do Juiz |
| `simulation_duration_ms` | histograma | performance |
| `simulation_status_total` | contador por status | funil |
| `sse_active_connections` | gauge | carga |
| `upload_rejected_total` | contador por motivo | segurança |

`GET /metrics` (texto Prometheus ou JSON simples no MVP).

---

## 4. Traces

- `trace_id` = `request_id` da requisição que originou a simulação.
- Spans: `upload`, `privacy_gate`, `gap_extractor`, `student_agent`, `class_agent`, `judge`, `constraints`, `persist`.
- Atributos: `simulation_id`, `page_count`, `student_count`, `tier`, `tokens`, `cost_usd`.
- Nunca anexar conteúdo.

No MVP, spans em memória + log estruturado; pronto para OTel.

---

## 5. Deploy

### 5.1 `docker-compose.yml` (esboço)

```yaml
services:
  backend:
    build: ./backend
    env_file: ./backend/.env
    ports: ["8000:8000"]
    volumes: ["./data:/app/data"]
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 10s
      retries: 3
  frontend:
    build: ./frontend
    environment:
      NEXT_PUBLIC_API_URL: http://localhost:8000
    ports: ["3000:3000"]
    depends_on: [backend]
```

### 5.2 Variáveis de ambiente

```env
# App
APP_ENV=demo
FRONTEND_ORIGIN=http://localhost:3000
DATA_DIR=./data
DATA_TTL_DAYS=30
SIMULATION_TIMEOUT_S=90
MAX_CONCURRENT_AGENTS=8

# Privacidade
SPACY_MODEL=pt_core_news_sm
PRIVACY_NER_TIMEOUT_MS=400
PRIVACY_REQUIRE_REVIEW_ON_LOW_CONFIDENCE=true

# LLM
LLM_PROVIDER=mock            # gemini | openai | anthropic | mock
LLM_FAST_MULTIMODAL_MODEL=...
LLM_FAST_TEXT_MODEL=...
LLM_REASONING_MODEL=...
LLM_TIMEOUT_FAST_S=20
LLM_TIMEOUT_PRO_S=35
LLM_MAX_RETRIES=1
LLM_USD_TO_BRL=5.60
LLM_BUDGET_USD_PER_SIM=0.10

# Segurança
RATE_LIMIT_PER_MIN=60
MAX_UPLOAD_MB=15
MAX_LESSON_PAGES=25
```

`.env.example` versionado; `.env` no `.gitignore`.

O bloco acima é o desenho original. As variáveis que o código lê hoje (`backend/app/config.py`) são:

| Variável | Padrão | Uso |
| :--- | :--- | :--- |
| `DATABASE_PATH` | `data/simulador.sqlite` | arquivo do SQLite |
| `LLM_PROVIDER` | `mock` | provedor da simulação de `/planejar`; único valor aceito |
| `FRONTEND_ORIGIN` | `http://localhost:3000` | origem liberada no CORS |
| `LLM_USD_TO_BRL` | `5.60` | conversão exibida na telemetria |
| `RATE_LIMIT_PER_MIN`, `UPLOAD_RATE_LIMIT_PER_MIN` | `60`, `10` | limites por IP |
| `MOCK_LATENCY_MS` | `0` (`700` no `make dev` e no compose) | espera sintética por agente |
| `MAX_CONCURRENT_AGENTS` | `8` | agentes em paralelo |
| `TRANSCRIBER_MODEL` | `small` | modelo do Whisper local do relato pós-aula (extra `audio`) |
| `PRACTICE_TEACHER_KEY` | ausente | chave docente dos links de prática, com 32 caracteres ou mais |
| `STUDENT_PORTAL_ORIGIN` | `http://127.0.0.1:8010` | origem do portal do aluno; HTTPS fora do loopback |
| `PASSWORD_ITERATIONS` | `600000` | custo do PBKDF2 da senha das contas; os testes usam um valor baixo |
| `SESSION_TTL_DAYS` | `30` | validade da sessão da conta, em dias |
| `LLM_API_KEY` | vazia | chave do OpenRouter para a orquestração de `/orquestrar`; vazia, nenhuma chamada sai |
| `LLM_BASE_URL` | `https://openrouter.ai/api/v1` | API compatível com OpenAI |
| `FAST_MODEL`, `VISION_MODEL`, `JUDGE_MODEL` | `deepseek/deepseek-v4.1-flash-1017` | modelo de cada papel da orquestração |
| `JUDGE_REASONING`, `JUDGE_REASONING_EFFORT` | `true`, `medium` | raciocínio estendido do Juiz |
| `FALLBACK_MODEL`, `FALLBACK_BASE_URL`, `FALLBACK_API_KEY` | `deepseek/deepseek-v4.1-flash`, vazias | troca automática se o modelo principal falhar; vazias, usam a base e a chave principais |
| `LLM_TIMEOUT_S`, `JUDGE_TIMEOUT_S` | `60`, `180` | tempo limite por chamada |
| `LLM_MAX_RETRIES`, `LLM_BACKOFF_S` | `2`, `1.5` | novas tentativas quando a saída do modelo é inválida; espera, em segundos, antes de repetir uma chamada que falhou |
| `LLM_BUDGET_USD` | `0.50` | teto de gasto por execução orquestrada |
| `TETO_MINUTOS_PROFESSOR` | `20` | minutos de professor que as microadaptações de uma aula podem somar |

`DATA_TTL_DAYS`, `SIMULATION_TIMEOUT_S`, as variáveis de NER e os modelos de LLM do desenho original (`LLM_FAST_TEXT_MODEL` e semelhantes) não existem no código.

---

## 6. Healthcheck e prontidão

`GET /health` verifica:

- SQLite acessível;
- modelo spaCy carregado;
- `privacy_gate_ready` (warm-up concluído);
- provider configurado (ou `mock`);
- chave presente quando provider ≠ `mock`.

`/health` retorna `200` só se o essencial estiver pronto. Um endpoint `/health/ready` separado pode ser usado pelo compose.

---

## 7. Runbook da demo

### 7.1 Sintomas e ações

| Sintoma | Diagnóstico | Ação imediata |
| :--- | :--- | :--- |
| Tela branca | frontend não subiu | `docker compose up frontend`; abrir console |
| `502` no frontend | backend caiu | reiniciar backend; checar `/health` |
| SSE não atualiza | proxy bufferizando | verificar `X-Accel-Buffering: no`; usar `curl` no endpoint |
| Simulação presa | job órfão/timeout | `POST /cancel`; reiniciar; usar aula exemplo |
| `LLM_TIMEOUT` | rede/provedor | trocar `LLM_PROVIDER=mock`; reiniciar backend |
| Privacidade lenta | modelo `lg`/memória | trocar para `sm`; reiniciar; warm-up |
| Banco travado | lock SQLite | aguardar `busy_timeout`; reiniciar |
| Custo alto | loop de reparo | verificar `constraint_violations_total`; reduzir budget |
| PII na tela | bug crítico | parar demo; não apresentar; abrir incidente |

### 7.2 Plano B (sem rede)

1. `LLM_PROVIDER=mock` no `.env`.
2. Reiniciar backend.
3. Rodar a jornada com fixtures.
4. Se o frontend falhar, usar o vídeo de 60 s.

### 7.3 Checklist T-30

- [ ] `docker compose up -d` sem erro.
- [ ] `/health` verde.
- [ ] 1 simulação completa cronometrada.
- [ ] Banco limpo (sem simulações de teste).
- [ ] Modo apresentação ativo.
- [ ] Backup de vídeo acessível.
- [ ] Notebook na tomada e notificações desligadas.

---

## 8. Backup e restauração

- Com a API parada, `data/simulador.sqlite` é copiado antes da demo: `cp data/simulador.sqlite data/backup_pre_demo.db`.
- Restaurar: parar backend, copiar o backup sobre `data/simulador.sqlite`, subir.
- Seed idempotente garante presets mesmo com banco parcial.
- Exportar `eval_report.md` e fixtures para pendrive/segundo notebook.

---

## 9. Custo e orçamento

- `llm_cost_usd_total` visível no `/metrics`.
- Alerta em log quando uma simulação excede `LLM_BUDGET_USD_PER_SIM`.
- Relatório diário (script) com custo médio por simulação.
- No evento, teto global (`LLM_DAILY_BUDGET_USD`) para evitar surpresa.

---

## 10. Critérios de aceite

1. Nenhum canário de PII aparece nos logs (teste automatizado).
2. `/health` reflete banco, spaCy e provider corretamente.
3. `/metrics` expõe latência, custo, fallback e violações.
4. Todo `FAILED` tem `code`, `stage` e `retryable`.
5. Runbook executável por alguém que não escreveu o código.
6. `docker compose up` sobe a stack completa em < 2 min.
7. Modo `mock` funciona sem rede.
8. Backup e restauração testados antes do pitch.
