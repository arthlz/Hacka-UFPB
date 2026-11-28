# Spec 03 — Backend API, Streaming SSE e Persistência

> **Diretórios:** `backend/app/api/` e `backend/app/db/`
> **Stack:** Python 3.11+, FastAPI, Uvicorn, SQLite (`aiosqlite` + SQLAlchemy async), Pydantic v2.
> **Objetivo:** uma API previsível, com erros acionáveis, streaming em tempo real e persistência leve o suficiente para 1 dia — e limpa o suficiente para um piloto.

---

## 1. Convenções da API

| Tema | Regra |
| :--- | :--- |
| Base | `/api` |
| Formato | JSON UTF-8; upload em `multipart/form-data` |
| Versão | `schema_version` no payload; mudanças incompatíveis exigem nova rota |
| Erros | Envelope `ApiError` (Spec 00), com `code` estável e `message` em pt-BR |
| IDs | Prefixados (`cls_`, `stu_`, `les_`, `sim_`) |
| Idempotência | `Idempotency-Key` em `POST /simulations/run` e `POST /students` |
| Paginação | `?limit=50&offset=0`; resposta `{ items, total, limit, offset }` |
| Rate limit | 60 req/min por IP no MVP; 10 uploads/min |
| CORS | `FRONTEND_ORIGIN` (padrão `http://localhost:3000`); em loopback, qualquer porta de `localhost`/`127.0.0.1` |
| Timezone | UTC em todas as respostas |

---

## 2. Persistência

### 2.1 Tabelas

| Tabela | Colunas principais | Observações |
| :--- | :--- | :--- |
| `classrooms` | `id PK`, `name`, `grade_level`, `subject`, `duration_minutes`, `student_count`, `noise_level`, `resources_json`, `teaching_assistant_present`, `is_preset`, `created_at` | 2 presets no seed. |
| `students` | `id PK`, `classroom_id FK NULL`, `pseudonym`, `display_label`, `cognitive_profile`, `teacher_observations`, `sensory_triggers_json`, `gap_map_json`, `data_origin`, `is_preset`, `created_at`, `deleted_at` | Nunca nome civil/CPF/matrícula. `classroom_id NULL` = preset compartilhado entre salas. |
| `lessons` | `id PK`, `filename`, `total_pages`, `pages_json`, `anonymization_audit_id`, `content_hash`, `created_at`, `deleted_at` | Apenas páginas sanitizadas. |
| `simulations` | `id PK`, `classroom_id FK`, `lesson_id FK`, `student_ids_json`, `status`, `context_fingerprint`, `parallel_feedback_json`, `judge_output_json`, `telemetry_json`, `failed_agents_json`, `error_json`, `reused_parallel_feedback`, `created_at`, `finished_at` | Histórico para comparar cenários. |
| `simulation_events` | `id PK`, `simulation_id FK`, `event_id`, `type`, `status`, `progress_pct`, `payload_json`, `emitted_at` | Permite replay do SSE e depuração. |
| `privacy_audits` | `id PK`, `audit_id UNIQUE`, `scope`, `mode`, `entity_counts_json`, `latency_ms`, `token_map_hash`, `residual_risk_json`, `requires_human_review`, `created_at` | Sem conteúdo cru; só metadados. |
| `users` | `id PK`, `email UNIQUE`, `password_hash`, `body_json`, `created_at` | Conta do professor. `password_hash` é PBKDF2-HMAC-SHA256 com sal; `body_json` guarda o perfil (nome, função, escola, rede, etapas, componentes). |
| `auth_sessions` | `token_hash PK`, `user_id FK`, `created_at`, `expires_at` | Só o SHA-256 do token opaco. Validade de 30 dias; apagar a conta remove as sessões. |
| `agent_cache` (opcional) | `key PK`, `value_json`, `expires_at` | Cache persistente para demo. |

### 2.2 Regras

- JSON columns para estruturas aninhadas; sem migrações complexas no MVP.
- `deleted_at` para soft delete; purge físico após TTL.
- Índices: `students(classroom_id)`, `simulations(classroom_id, created_at)`, `simulation_events(simulation_id, emitted_at)`.
- `PRAGMA journal_mode=WAL` e `busy_timeout=5000` para concorrência leve.
- Nunca logar o conteúdo de `teacher_observations` ou `pages_json`.
- Nunca logar senha, token de sessão ou `password_hash`; o token só existe em claro na resposta do login e no navegador do professor.

### 2.3 Seed idempotente (`db/seed.py`)

Executado no `lifespan`, com `INSERT ... ON CONFLICT DO NOTHING`:

- **`cls_restrita`**: "Escola Estadual — 8º Ano B (Infraestrutura Restrita)", 50 min, 38 alunos, ruído alto, recursos `whiteboard` + `printed_handouts`.
- **`cls_completa`**: "Escola Equipada — 8º Ano A (Infraestrutura Digital)", 50 min, 28 alunos, ruído moderado, recursos `whiteboard` + `printed_handouts` + `projector` + `internet`.
- **`stu_tea`** `[ALUNO_A]`: TEA Nível 1; hipersensibilidade a ruído; literalidade; necessidade de previsibilidade visual.
- **`stu_dislexia`** `[ALUNO_B]`: dislexia; dificuldade com blocos densos e fonte pequena; bom raciocínio com esquemas curtos.
- **`stu_defasagem`** `[ALUNO_C]`: defasagem em pré-requisitos; acerta operações diretas; trava em frações e problemas de múltiplas etapas.
- **`les_demo_mat`**: aula de 6 páginas de equações do 1º grau (Spec 05).

> Os 3 alunos preset têm `classroom_id = NULL` (perfis compartilhados). Alunos criados ao vivo pertencem à sala informada. Ao trocar de cenário, os presets continuam disponíveis; alunos customizados só aparecem na sala de origem.

O seed falha de forma **não fatal** se o banco já tiver dados; loga `seed_skipped`.

---

## 3. Endpoints

### 3.1 Saúde

`GET /health` → `200`

```json
{
  "status": "ok",
  "checks": {
    "database": "ok",
    "spacy_model": "ok",
    "privacy_gate_ready": true,
    "llm_provider": "mock",
    "llm_key_present": true
  },
  "version": "1.0.0",
  "uptime_s": 312
}
```

`503` se `database` ou `spacy_model` falharem. `llm_provider=mock` é `ok` (demo offline).

### 3.2 Contas

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Cria conta e sessão. Body: `name`, `email`, `password`, `role` e os opcionais `school`, `network`, `stages`, `subjects`. `409 EMAIL_IN_USE`; `422 INVALID_EMAIL`/`WEAK_PASSWORD`. |
| `POST` | `/api/auth/login` | Confere e-mail e senha. `401 INVALID_CREDENTIALS`, com a mesma mensagem para e-mail inexistente e senha errada. |
| `GET` | `/api/auth/me` | Perfil da sessão (`Authorization: Bearer <token>`). `401 UNAUTHORIZED` sem token ou com sessão expirada. |
| `PUT` | `/api/auth/me` | Atualiza nome, função, escola, rede, etapas e componentes. O e-mail não muda por aqui. |
| `POST` | `/api/auth/logout` | Apaga a sessão do token. `204`. |
| `DELETE` | `/api/auth/me` | Apaga a conta e as sessões. `204`. |

**Aceite:** a senha nunca volta em resposta nem aparece no banco em claro; duas contas com a mesma senha têm hashes diferentes; o token só vale como `Bearer`.

### 3.3 Salas

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `GET` | `/api/classrooms` | Lista salas (presets + custom). |
| `POST` | `/api/classrooms` | Cria sala; body `ClassroomContext` sem `id`. |
| `PUT` | `/api/classrooms/{id}` | Atualiza restrições; retorna sala + `constraint_fingerprint`. |

**Aceite:** alterar `available_resources` altera o fingerprint; `name`/`notes` não alteram.

### 3.4 Alunos e Privacy Gate

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `GET` | `/api/students?classroom_id=...` | Lista perfis. |
| `POST` | `/api/students/preview-privacy` | Roda **só** o Privacy Gate e retorna o diff. |
| `POST` | `/api/students` | Cria aluno (scrub + gap map). |
| `DELETE` | `/api/students/{id}` | Soft delete (presets protegidos por padrão). |
| `GET` | `/api/students/{id}/export` | Exporta JSON sanitizado. |

**`POST /api/students/preview-privacy`** (`multipart/form-data`)

- `teacher_observations` (texto, ≤ 4.000 chars)
- `exam_file` (opcional: PDF/PNG/JPG, ≤ 15 MB)

Resposta `200`:

```json
{
  "privacy": {
    "audit_id": "aud_01H...",
    "mode": "full_ner",
    "sanitized_text": "Estudante [ALUNO_D], [CPF_REMOVIDO] — TDAH combinado...",
    "entities_removed": [
      {"entity_type": "PERSON", "detector": "ner", "confidence": 0.93,
       "original_span": [10, 28], "sanitized_span": [10, 19],
       "masked_preview": "Ma*** Co*** Li***", "replacement_token": "[ALUNO_D]"}
    ],
    "entity_counts": {"PERSON": 1, "CPF": 1},
    "token_map_hash": "sha256:...",
    "latency_ms": 61.2,
    "latency_breakdown": {"extract": 2.1, "regex": 1.4, "ner": 57.7},
    "residual_risk_notes": [],
    "requires_human_review": false
  },
  "exam_preview": {
    "pages": [{"page_index": 1, "text_quality": "GOOD", "has_pii_header": true}]
  }
}
```

**Aceite:** nenhum valor cru de PII na resposta; latência exibida; `requires_human_review` coerente.

**`POST /api/students`** (`multipart/form-data`)

- `classroom_id`, `cognitive_profile`, `teacher_observations`, `sensory_triggers` (JSON array), `exam_file` (opcional), `reviewed` (`true` quando o professor confirmou a revisão humana).

Fluxo: scrub → (se prova) `gap_extractor` → persiste → `201`.

```json
{
  "student": { "id": "stu_01H...", "pseudonym": "[ALUNO_D]", "...": "..." },
  "privacy": { "audit_id": "aud_01H...", "...": "..." },
  "gap_extraction": { "status": "ok", "is_fallback": false }
}
```

**Aceite:** se `requires_human_review=true` no scrub, retornar `409 PRIVACY_REVIEW_REQUIRED` até o cliente enviar `reviewed=true`.

### 3.5 Aulas

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `GET` | `/api/lessons` | Lista materiais. |
| `POST` | `/api/lessons/upload` | Upload + extração + scrub. |
| `DELETE` | `/api/lessons/{id}` | Soft delete. |

**`POST /api/lessons/upload`**

- Limites: **15 MB**, **25 páginas**, PDF.
- Validação: magic bytes `%PDF`, sem JavaScript, sem formulários acionáveis.
- Fluxo: extrai → sanitiza → persiste → `201` com `{ lesson, privacy }`.
- Erros: `415 UNSUPPORTED_MEDIA_TYPE`, `413 PAYLOAD_TOO_LARGE`, `422 LESSON_TOO_MANY_PAGES`.

**Aceite:** PDF com `author` no metadado não expõe o valor; nome do arquivo é substituído por hash.

### 3.6 Simulações

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `POST` | `/api/simulations/run` | Dispara pipeline; `202`. |
| `GET` | `/api/simulations/{id}/events` | SSE de progresso. |
| `GET` | `/api/simulations/{id}` | Payload completo. |
| `POST` | `/api/simulations/switch-context` | Reavalia para outra sala. |
| `POST` | `/api/simulations/{id}/cancel` | Cancela job em andamento. |
| `DELETE` | `/api/simulations/{id}` | Remove simulação (soft delete + purge). |
| `GET` | `/api/simulations?classroom_id=...` | Histórico. |

**`POST /api/simulations/run`**

```json
{
  "classroom_id": "cls_restrita",
  "lesson_id": "les_demo_mat",
  "student_ids": ["stu_tea", "stu_dislexia", "stu_defasagem"]
}
```

`202`:

```json
{
  "simulation_id": "sim_01H...",
  "status": "CREATED",
  "events_url": "/api/simulations/sim_01H.../events",
  "result_url": "/api/simulations/sim_01H..."
}
```

Validações: sala/aula/alunos existem; `student_ids` pertencem à sala (ou são globais); 1–10 alunos.

**`GET /api/simulations/{id}/events`** (`text/event-stream`)

```http
HTTP/1.1 200 OK
Content-Type: text/event-stream
Cache-Control: no-cache
Connection: keep-alive
X-Accel-Buffering: no
```

```text
id: evt_01H1
event: STATUS_CHANGED
data: {"schema_version":"1.0","event_id":"evt_01H1","simulation_id":"sim_01H...","type":"STATUS_CHANGED","status":"ANONYMIZING","progress_pct":10,"message":"Protegendo dados locais...","payload":{},"emitted_at":"2026-11-28T14:03:00Z"}

id: evt_01H2
event: AGENT_COMPLETED
data: {"...":"...","agent":"student:stu_tea","payload":{"latency_ms":1820,"risk":"HIGH"}}
```

Regras:

- `id:` = `event_id`; suporte a `Last-Event-ID` para replay a partir do banco.
- `HEARTBEAT` a cada 15 s (`: ping` ou evento com `type=HEARTBEAT`).
- Terminal: `COMPLETED` ou `FAILED`; após terminal, fechar a conexão.
- Se a simulação já terminou, o endpoint **replaya** os eventos persistidos e fecha.
- Desconexão do cliente **não** cancela o job (o resultado fica disponível em `GET /{id}`).

**`GET /api/simulations/{id}`** → `{ classroom, lesson, students, parallel_feedback, judge_output, telemetry, status, failed_agents }`.

**`POST /api/simulations/switch-context`**

```json
{
  "base_simulation_id": "sim_01H...",
  "target_classroom_id": "cls_completa",
  "mode": "full"
}
```

- `mode="full"` (padrão): reutiliza `gap_map`, re-simula turma + alunos + juiz.
- `mode="judge_only"`: reutiliza `parallel_feedback`, re-simula só o juiz; marca `reused_parallel_feedback=true`.
- Resposta `202` com novo `simulation_id` e `events_url`.

**Aceite:** `judge_only` responde em ≤ 3 s; `full` em ≤ 6 s; plano muda quando os recursos mudam.

### 3.7 Exportação

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `GET` | `/api/simulations/{id}/export.md` | Plano consolidado + PEI em Markdown. |
| `GET` | `/api/simulations/{id}/export.json` | Payload completo sanitizado. |

---

## 4. Execução em background

- `asyncio.create_task` com registro em `app.state.jobs[simulation_id]`.
- `asyncio.Queue` por simulação para o broker SSE.
- `cancel_token` por job; `POST /cancel` sinaliza e persiste `CANCELLED`.
- Timeout global de 90 s.
- **Limitação declarada:** reinício do processo perde jobs em andamento. O MVP marca simulações órfãs como `FAILED` no startup (`status IN (CREATED, ANONYMIZING, SIMULATING_PARALLEL, JUDGING_CONSTRAINTS)` com `created_at` antigo). Em produção, trocar por worker/fila.

---

## 5. Segurança de upload e entrada

| Controle | Implementação |
| :--- | :--- |
| Tamanho | `Content-Length` + leitura limitada (15 MB); rejeitar cedo. |
| Tipo | Magic bytes (`%PDF`, `\x89PNG`, `\xFF\xD8`), não só extensão. |
| Páginas | ≤ 25 no MVP. |
| PDF ativo | Rejeitar JavaScript, `Launch`, formulários acionáveis, anexos embutidos. |
| Zip bomb | Não descompactar; PDFs são lidos por biblioteca com limites. |
| Nome de arquivo | Ignorar o nome do usuário; gerar `les_<sha8>.pdf`. |
| Path traversal | Nunca usar nome do usuário em path. |
| Prompt injection | Spec 07: conteúdo delimitado + validação de saída. |
| Logs | Nunca logar corpo multipart, texto extraído ou observações. |
| Segredos | Env apenas; nunca no bundle do frontend. |
| CORS | Origem explícita; sem `*` com credenciais. |

---

## 6. Tratamento de erros

```json
{
  "schema_version": "1.0",
  "code": "LESSON_TOO_MANY_PAGES",
  "message": "O PDF tem 31 páginas; o limite do MVP é 25.",
  "details": {"pages": 31, "limit": 25},
  "request_id": "req_01H...",
  "retryable": false
}
```

- `request_id` ecoado no header `X-Request-ID` e nos logs.
- Nunca expor stack trace, SQL ou nome de modelo interno.
- `FAILED` de simulação carrega `code` + `message` amigável + `retryable`.
- Erros de LLM são traduzidos: `LLM_TIMEOUT` → "O provedor de IA demorou; tente novamente ou use o modo demonstração."

---

## 7. Critérios de aceite e testes (`tests/test_pipeline_e2e.py`)

1. **Fluxo completo:** upload de aula + prova → `preview-privacy` → `POST /students` → `POST /simulations/run` → SSE até `COMPLETED` → `GET /{id}` com `judge_output` válido.
2. **SSE:** todos os estágios chegam em ordem; `progress_pct` monotônico; terminal fecha a conexão.
3. **Replay:** conectar após o término recebe todos os eventos persistidos.
4. **Reconexão:** `Last-Event-ID` retoma sem duplicar.
5. **Idempotência:** duas chamadas com a mesma `Idempotency-Key` retornam o mesmo `simulation_id`.
6. **Cancelamento:** `POST /cancel` leva a `CANCELLED` e libera recursos.
7. **Upload inválido:** `.exe` renomeado para `.pdf` → `415`; 30 páginas → `422`.
8. **Sem PII em log:** capturar logs do fluxo e afirmar ausência de canários.
9. **Health:** banco indisponível → `503`; modo `mock` → `200`.
10. **Custo:** telemetria presente e ≤ US$ 0,10.
11. **Soft delete:** aluno removido não aparece na listagem nem em nova simulação.
12. **Contrato:** resposta de erro sempre no envelope `ApiError`.

---

## 8. Fora de escopo (MVP)

- Recuperação de senha, troca de e-mail, RBAC e sessões em vários dispositivos com revogação individual.
- Dados separados por conta: as turmas continuam compartilhadas na demo, e os endpoints de salas, alunos, aulas e simulações seguem abertos — a sessão identifica o professor, mas não é exigida por eles.
- Multi-tenant e billing.
- Fila distribuída (Redis/Celery) e jobs duráveis.
- WebSocket bidirecional.
- Migrações Alembic (schema criado no startup; no piloto, adotar).
- Armazenamento em nuvem (S3) para artefatos.
