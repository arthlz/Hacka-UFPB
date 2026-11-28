# Spec 03 — Backend API, Streaming SSE e Persistência

> **Diretórios:** `backend/app/api/` e `backend/app/db/`
> Python 3.11+, FastAPI, Uvicorn, SQLite com `aiosqlite` e Pydantic v2.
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
| Idempotência | `Idempotency-Key` em `POST /simulations/run`, `POST /students`, na criação de atividades e folhas e no registro pós-aula |
| Paginação | `?limit=50&offset=0`; resposta `{ items, total, limit, offset }` |
| Rate limit | 60 req/min por IP no MVP; 10 uploads/min |
| CORS | `FRONTEND_ORIGIN` (padrão `http://localhost:3000`); em loopback, qualquer porta de `localhost`/`127.0.0.1` |
| Timezone | UTC em todas as respostas |

---

## 2. Persistência

### 2.1 Tabelas em uso

O banco padrão é `data/simulador.sqlite`. A API usa SQL direto com `aiosqlite`. A coluna `body` guarda o JSON do registro. [Definição física das tabelas](../backend/app/db/database.py)

| Tabela | Colunas físicas | Conteúdo ou vínculo |
| --- | --- | --- |
| `classrooms` | `id`, `body` | Contexto editável da turma, incluindo duração, lotação, ruído e recursos. |
| `students` | `id`, `body`, `deleted_at` | Perfil por pseudônimo, vínculo de turma e mapa de lacunas. Perfis compartilhados têm `classroom_id` nulo no JSON. |
| `lessons` | `id`, `body`, `deleted_at` | Documento de aula com páginas sanitizadas, índice a partir de 1 e hash do texto por página. O upload persiste o texto extraído. |
| `simulations` | `id`, `status`, `body`, `deleted_at` | Cópia da sala, dos perfis e do documento de entrada. No término bem-sucedido, inclui os pareceres, o plano validado e a telemetria. |
| `simulation_events` | `seq`, `id`, `simulation_id`, `body` | Sequência de eventos por execução, com índice `event_cursor(simulation_id, seq)` para retomar o SSE. |
| `lesson_reviews` | `id` | Referência à aula cujo texto foi conferido para uso na simulação. |
| `privacy_audits` | `id`, `body` | Escopo e metadados da pseudonimização, como contagens, tempos e hash do mapa de aliases. |
| `idempotency` | `scope`, `key_hash`, `fingerprint`, `object_id` | Chave composta por escopo e hash da chave do cliente. Permite repetir requisições de cadastro e de simulação. |
| `users` | `id`, `email`, `password_hash`, `body`, `created_at` | Conta do professor (§3.11). `email` é único; `password_hash` é PBKDF2-HMAC-SHA256 com sal por conta; `body` guarda o perfil (nome, função, escola, rede, etapas, componentes). |
| `auth_sessions` | `token_hash`, `user_id`, `created_at`, `expires_at` | Sessão da conta. Guarda só o SHA-256 do token opaco, com validade de 30 dias. Apagar a conta remove as sessões. |

A ampliação acrescenta as tabelas abaixo. Os modelos de leitura e escrita estão em [planning.py](../backend/app/schemas/planning.py) e [post_lesson.py](../backend/app/schemas/post_lesson.py). As regras de integridade ficam em [repositories.py](../backend/app/db/repositories.py), para a API e o motor de IA gravarem do mesmo jeito.

| Tabela | Colunas físicas | Decisão já representada |
| --- | --- | --- |
| `classroom_layouts` | `classroom_id`, `body` | Uma disposição habitual por sala, reutilizável nos encontros. |
| `activities` | `id`, `simulation_id`, `page_index`, `position`, `body`, `deleted_at` | Cada atividade pertence a uma execução. A posição é única para a execução e página, inclusive quando a página está ausente. |
| `sheets` | `id`, `simulation_id`, `activity_id`, `base_sheet_id`, `kind`, `status`, `body`, `deleted_at` | Cada folha pertence a uma atividade e execução. Índices permitem encontrá-la por atividade ou por execução e estado. O gatilho `approved_sheet_frozen` protege o conteúdo, o tipo e o estado de uma versão aprovada. |

| `post_lesson_records` | `id`, `simulation_id`, `body`, `deleted_at` | Registro pós-aula do professor. Uma execução tem um registro ativo por vez; um índice único parcial garante isso. |
| `pei_suggestions` | `id`, `record_id`, `student_id`, `status`, `body` | Sugestões para o PEI nascidas do registro. O gatilho `decided_suggestion_frozen` impede mudar uma sugestão já aprovada ou rejeitada. |
| `practice_links`, `practice_attempts` | ver [practice.py](../backend/app/db/practice.py) | Atribuições do portal do aluno e escolhas fechadas. O banco guarda o hash do token. Excluir o aluno apaga os links e as tentativas dele. |
| `turmas_orquestradas`, `aulas_orquestradas`, `aula_eventos` | `id`, `body`; a aula tem `turma_id` e `status`; o evento tem `seq` e `aula_id` | Turma, aula e eventos da orquestração agêntica (§3.10). O índice `aula_evento_cursor(aula_id, seq)` retoma o SSE. Não se ligam às tabelas da simulação. |

### 2.2 Regras

- O histórico de uma execução é lido da cópia feita ao aceitar o run. Alterar a sala ou cadastrar outro aluno preserva os insumos do plano anterior. O arquivo do banco precisa permanecer no mesmo disco ou volume para recuperar o resultado após reiniciar a API.
- Uma nova intenção de simular cria outro ID. Em `POST /api/simulations/run`, repetir a chave e o conteúdo devolve o ID existente. Reutilizar a chave com outro conteúdo retorna `409 CONFLICT`.
- O progresso de cada agente que conclui gera um evento com risco e latência. Os pareceres completos, o resultado do Juiz e o evento `COMPLETED` são gravados na mesma transação final. Gravar cada parecer completo à medida que chega continua sendo uma extensão possível para recuperar trabalho interrompido.
- A exclusão lógica usa `deleted_at` para alunos, aulas, simulações, atividades, folhas e registros pós-aula. Excluir a simulação retira da consulta tudo o que pertence a ela. Só os links de prática expiram sozinhos. Expiração dos demais registros e cache persistente de agentes pertencem ao roteiro de evolução.
- A execução guarda, além das cópias de entrada, a intenção pedagógica (`intent`), os ajustes do encontro com o mapa usado (`encounter`) e o papel de cada material (`materials`). A sala copiada é a efetiva daquele dia; a sala habitual não muda. Execuções gravadas antes da ampliação têm os materiais derivados das cópias na leitura.
- Todo texto livre do professor passa pelo scrub antes de ser gravado, e o registro guarda o `anonymization_audit_id` correspondente. A versão aprovada de uma folha e a sugestão de PEI decidida são imutáveis no próprio banco.
- `journal_mode=WAL`, `foreign_keys=ON` e `busy_timeout=5000` dão suporte à concorrência local. Os logs operacionais registram IDs e métricas. Observações de estudantes e texto de páginas ficam fora dos logs.
- Senha, token de sessão e `password_hash` nunca vão para log. O token só existe em claro na resposta do login e no navegador do professor.

O vínculo em `lesson_reviews` serve à conferência de privacidade da entrada. Na ampliação, a aprovação da folha usa o estado da versão em `sheets`, com referência à atividade que a produziu. [Decisões sobre atividades e materiais](10-planejamento-inclusivo-e-materiais.md)

### 2.3 Seed idempotente (`db/seed.py`)

O `lifespan` inicializa o banco e carrega os seguintes registros com `INSERT OR IGNORE`.

- **`cls_restrita`**: "Escola Estadual — 8º Ano B (Infraestrutura Restrita)", 50 min, 38 alunos, ruído alto, recursos `whiteboard` + `printed_handouts`.
- **`cls_completa`**: "Escola Equipada — 8º Ano A (Infraestrutura Digital)", 50 min, 28 alunos, ruído moderado, recursos `whiteboard` + `printed_handouts` + `projector` + `internet`.
- **`stu_tea`** `[ALUNO_A]`: TEA Nível 1; hipersensibilidade a ruído; literalidade; necessidade de previsibilidade visual.
- **`stu_dislexia`** `[ALUNO_B]`: dislexia; dificuldade com blocos densos e fonte pequena; bom raciocínio com esquemas curtos.
- **`stu_defasagem`** `[ALUNO_C]`: defasagem em pré-requisitos; acerta operações diretas; trava em frações e problemas de múltiplas etapas.
- **`les_demo_mat`**: aula de 6 páginas de equações do 1º grau (Spec 05).

> Os 3 alunos preset têm `classroom_id = NULL` (perfis compartilhados). Alunos criados ao vivo pertencem à sala informada. Ao trocar de cenário, os presets continuam disponíveis; alunos customizados só aparecem na sala de origem.

Uma nova inicialização insere apenas os IDs ausentes. Os registros já existentes conservam as edições.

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

`503` se `database` ou `spacy_model` falharem. `llm_provider=mock` é `ok` (demo offline). `llm_key_present` diz se `LLM_API_KEY` está configurada; só a orquestração (§3.10) usa a chave.

### 3.2 Salas

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `GET` | `/api/classrooms` | Lista salas (presets + custom). |
| `GET` | `/api/classrooms/{id}` | Carrega o contexto, a assinatura de restrições e as regras ativas. |
| `POST` | `/api/classrooms` | Cria sala; body `ClassroomContext` sem `id`. |
| `PUT` | `/api/classrooms/{id}` | Atualiza restrições; retorna sala + `constraint_fingerprint`. |
| `GET` | `/api/classrooms/{id}/layout` | Disposição habitual da sala (`ClassroomLayout`). Sem mapa salvo, devolve um mapa vazio com `updated_at` nulo. |
| `PUT` | `/api/classrooms/{id}/layout` | Grava o mapa (`RoomMap`). Só aceita perfis da própria sala ou compartilhados. |
| `POST` | `/api/classrooms/{id}/room-reading` | Recebe as medidas de claridade e cor das fotos da sala vazia (`PhotoSignals`) e propõe o preenchimento (`RoomReading`). Não grava e não recebe a imagem. Foto com pessoas é recusada (`422 ROOM_PHOTO_HAS_PEOPLE`). |

**Aceite:** alterar `available_resources` altera o fingerprint; `name`/`notes` não alteram.

### 3.3 Alunos e Privacy Gate

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `GET` | `/api/students?classroom_id=...` | Lista perfis. |
| `POST` | `/api/students/preview-privacy` | Roda **só** o Privacy Gate e retorna o diff. |
| `POST` | `/api/students` | Cria aluno (scrub + gap map). |
| `PUT` | `/api/students/{id}` | Edita o perfil escrito pelo professor, com a mesma conferência de privacidade. |
| `DELETE` | `/api/students/{id}` | Soft delete (presets protegidos por padrão). |
| `GET` | `/api/students/{id}/export` | Exporta JSON sanitizado. |

**`POST /api/students/preview-privacy`** (`multipart/form-data`)

- `teacher_observations` (texto, ≤ 4.000 chars)
- `exam_file` (opcional: PDF/PNG/JPG, ≤ 15 MB)
- Campos da ficha, todos opcionais: `student_name`, `cognitive_profile`, `mastered_skills`, `barriers`, `supports` e `sensory_triggers` (as listas vão como JSON). O nome só serve para o scrub reconhecer o titular; não é gravado nem devolvido.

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

### 3.4 Aulas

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

### 3.5 Simulações

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `POST` | `/api/simulations/run` | Dispara pipeline; `202`. |
| `GET` | `/api/simulations/{id}/events` | SSE de progresso. |
| `GET` | `/api/simulations/{id}` | Payload completo. |
| `POST` | `/api/simulations/switch-context` | Reavalia para outra sala. |
| `POST` | `/api/simulations/{id}/cancel` | Cancela job em andamento. |
| `DELETE` | `/api/simulations/{id}` | Marca a simulação como excluída e a retira da consulta. |
| `GET` | `/api/simulations?classroom_id=...&lesson_id=...` | Histórico, do mais recente para o mais antigo. Os dois filtros são opcionais. |

Além de `classroom_id`, `lesson_id`, `student_ids` e `reviewed`, o run aceita três campos opcionais: `intent` (`PedagogicalIntent`), `encounter` (`EncounterSetup`) e `references` (até 5 materiais: outro documento ou uma folha aprovada). Documento de referência importado segue a mesma conferência de privacidade da aula. A troca de sala leva a intenção e as referências e deixa os ajustes do encontro anterior.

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
- O stream encerra em `COMPLETED`, `FAILED` ou `CANCELLED`.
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

### 3.6 Exportação

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `GET` | `/api/simulations/{id}/export.md` | Plano consolidado + PEI em Markdown. |
| `GET` | `/api/simulations/{id}/export.json` | Payload completo sanitizado. |

### 3.7 Materiais por atividade

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `GET` | `/api/simulations/{id}/materials` | O que entrou na execução (papel, origem, versão e localizadores) e as folhas de cada atividade. `?status=APPROVED` traz só as aprovadas. |
| `GET` `POST` | `/api/simulations/{id}/activities` | Lista e cria atividades. A página e as microadaptações citadas precisam ser do plano daquela execução. |
| `GET` `DELETE` | `/api/activities/{id}` | Lê ou retira a atividade e suas folhas da consulta. |
| `GET` `POST` | `/api/activities/{id}/sheets` | Lista e cria folhas. `BASE` vai para a turma; `ADAPTED` exige a folha-base da mesma atividade e ao menos um destinatário da execução. |
| `GET` `PUT` `DELETE` | `/api/sheets/{id}` | Lê, edita o rascunho ou remove. A folha-base com versões personalizadas ativas não pode ser removida. |
| `POST` | `/api/sheets/{id}/approve` | Decisão pedagógica do professor. Repetir não muda nada. |
| `GET` | `/api/sheets/{id}/student-copy` | Cópia imprimível (`StudentSheetCopy`): título e conteúdo, sem a visão docente. `409` enquanto a versão for rascunho. |

**Aceite:** a versão aprovada recusa edição (`409`) e a correção nasce como nova versão com `derived_from`; a cópia do estudante nunca traz evidências, observações nem justificativa; a versão aprovada é recuperada pela execução depois de reiniciar a API no mesmo banco.

### 3.8 Registro pós-aula

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `POST` | `/api/simulations/{id}/post-lesson/preview` | `multipart/form-data` com `account` (texto) ou `audio_file` (WebM, Ogg, MP3, M4A ou WAV; até 15 MB e 5 minutos). Devolve o relato pseudonimizado, os metadados da fala e as pessoas citadas sem vínculo com perfil. Não grava. |
| `POST` | `/api/simulations/{id}/post-lesson` | Grava o registro (`PostLessonRecord`): relato, duração real, páginas que não couberam, o que mudou, adaptações aplicadas e participação. Gera as sugestões para o PEI. |
| `GET` `DELETE` | `/api/simulations/{id}/post-lesson` | Lê ou remove o registro da execução. |
| `POST` | `/api/pei-suggestions/{id}/decision` | `{"decision": "APPROVED" \| "REJECTED"}`. Uma sugestão decidida não muda. |
| `GET` | `/api/students/{id}/pei-updates` | Atualizações do PEI que o professor aprovou, da mais antiga para a mais nova. |

- A fala é transcrita no próprio servidor (Whisper local, extra `audio`). O áudio e a transcrição crua ficam só na memória. Sem o extra instalado: `503 TRANSCRIBER_UNAVAILABLE`.
- Registro com texto livre exige `reviewed=true`; sem isso, `409 PRIVACY_REVIEW_REQUIRED`. Só campos estruturados dispensam a conferência.
- O registro depende de um plano concluído e só cita adaptações, perfis e páginas daquela execução.
- Se o agente das sugestões falhar, o relato é gravado assim mesmo e a resposta informa `pei_generation.status = "failed"`.

### 3.9 Prática do aluno

`POST /api/practice-links` e `GET`/`DELETE /api/practice-links/{id}` exigem a chave docente (`PRACTICE_TEACHER_KEY`). As rotas do aluno ficam em um processo separado (`app.student_portal`), que não monta as rotas docentes. [Uso, privacidade e limites](../docs/portal-aluno.md)

### 3.10 Orquestração agêntica

Rotas de `/orquestrar`, com prefixo `/api/orquestracao` ([api/orquestracao.py](../backend/app/api/orquestracao.py)). Usam um modelo real pelo OpenRouter e contratos próprios ([orquestracao/schemas.py](../backend/app/orquestracao/schemas.py)), fora dos contratos congelados da Spec 00. O cliente tipado é `frontend/src/lib/orquestracaoApi.ts`.

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `GET` | `/status` | Modelos configurados, `deepseek_ativo` (há chave) e disciplinas com catálogo da BNCC. |
| `GET` | `/bncc/sugestoes` | `?disciplina=&serie=&assunto=`. Ranqueia o catálogo local, sem modelo, e explica cada habilidade em português. |
| `POST` | `/salas/analisar-imagens` | `multipart/form-data` com 1 a 4 `imagens` (PNG, JPG ou WebP, até 10 MB cada e 15 MB no total), `observacao_professor` e `sala_sem_pessoas=true`. Devolve cadeiras, grade, estruturas e marcadores como proposta. Não grava a imagem. |
| `POST` | `/conteudos-base/extrair` | Capítulo em PDF, TXT ou Markdown. Devolve o texto pseudonimizado por página. |
| `POST` `GET` | `/turmas` | Cria (`201`) e lista turmas. A criação pseudonimiza os textos e estrutura os perfis; se o modelo falhar, usa o relato do professor e avisa. |
| `GET` | `/turmas/{id}` | Lê a turma. |
| `DELETE` | `/turmas/{id}` | Remove a turma, as aulas e os eventos. |
| `PUT` | `/turmas/{id}/sala` | O professor confirma ou corrige cadeiras, grade e estruturas. |
| `POST` | `/turmas/{id}/aulas` | Inicia a aula em segundo plano (`202`). Habilidade fora do catálogo: `422`. |
| `GET` | `/aulas`, `/aulas/{id}` | Lista e lê aulas. |
| `DELETE` | `/aulas/{id}` | Remove a aula e os eventos e cancela a execução em andamento. |
| `GET` | `/aulas/{id}/eventos` | SSE com replay e `Last-Event-ID`. |
| `GET` | `/aulas/{id}/plano.md`, `/aulas/{id}/roteiro-slides.md` | Exportações em Markdown, com rótulos legíveis no lugar dos enums. |
| `GET` | `/aulas/{id}/plano.pdf` | Plano inclusivo em PDF (barreiras, três camadas, rubrica e monitoramento). |
| `POST` | `/aulas/{id}/validar` | Registra que o professor aceitou aquela versão do plano. |
| `POST` | `/aulas/{id}/revisoes` | `{ajustes, rodadas}`. Gera uma nova versão a partir do plano entregue (`202`). |
| `POST` | `/aulas/{id}/material-avaliacao` | Cria (ou reaproveita) o `LessonDocument` a partir do documento de slides e o devolve para a Avaliação da aula. Sem exportar e subir PDF. |

- A aula passa por `CRIADA`, `PLANEJANDO_RASCUNHO`, `RODADA_1_PARECERES`, `RODADA_2_MURAL`, `ORQUESTRADOR_JUIZ` e `GERANDO_SLIDES_BASE` até `CONCLUIDA` ou `FALHOU`. Ao iniciar, a API marca como `FALHOU` a aula que ficou no meio do caminho.
- Sem `sala_sem_pessoas=true`, a análise de imagens responde `409 PRIVACY_REVIEW_REQUIRED` antes de ler os arquivos. Sem `LLM_API_KEY` ou com o provedor fora do ar, responde `503 LLM_UNAVAILABLE`.
- Todo texto do professor passa pelo `scrub` antes do provedor; os alunos seguem como `ALUNO_NN`, e nome real ou diagnóstico não aparecem em SSE, exportação nem resposta.
- A falha de um agente-aluno não derruba a aula: ele entra em `nao_avaliados` e fica fora das réplicas e das microadaptações.
- Remoção: excluir uma aula cancela a execução em andamento e apaga a aula com os eventos; excluir uma turma apaga também as aulas e os eventos dela.
- O `material-avaliacao` usa uma página por lâmina de `documento_slides` (ou, sem slides, as etapas do plano) e grava um `LessonDocument` em `lessons`, com `filename=plano-{aula}.md` e sem auditoria de privacidade: o conteúdo nasceu do texto já pseudonimizado. Repetir o pedido devolve o mesmo material. A Avaliação da aula roda esse material no mock como se fosse um PDF enviado.

### 3.11 Contas

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `POST` | `/api/auth/register` | Cria conta e sessão. Body: `name`, `email`, `password`, `role` e os opcionais `school`, `network`, `stages`, `subjects`. `409 EMAIL_IN_USE`; `422 INVALID_EMAIL`/`WEAK_PASSWORD`. |
| `POST` | `/api/auth/login` | Confere e-mail e senha. `401 INVALID_CREDENTIALS`, com a mesma mensagem para e-mail inexistente e senha errada. |
| `GET` | `/api/auth/me` | Perfil da sessão (`Authorization: Bearer <token>`). `401 UNAUTHORIZED` sem token ou com sessão expirada. |
| `PUT` | `/api/auth/me` | Atualiza nome, função, escola, rede, etapas e componentes. O e-mail não muda por aqui. |
| `POST` | `/api/auth/logout` | Apaga a sessão do token. `204`. |
| `DELETE` | `/api/auth/me` | Apaga a conta e as sessões. `204`. |

**Aceite:** a senha nunca volta em resposta nem aparece no banco em claro; duas contas com a mesma senha têm hashes diferentes; o token só vale como `Bearer`.

---

## 4. Execução em background

- As tarefas em `asyncio` ficam em `app.state.jobs.running`, indexadas pelo ID da execução.
- Cada assinante SSE lê o banco com seu próprio cursor. Uma `asyncio.Condition` sinaliza os leitores após o commit.
- O cancelamento do professor e o limite global de 90 s levam a `CANCELLED`. Ao iniciar, a API marca execuções órfãs não terminais como `FAILED` com código `INTERRUPTED`. Execuções concluídas podem ser consultadas pelo ID.

---

## 5. Segurança de upload e entrada

| Controle | Implementação |
| :--- | :--- |
| Tamanho | `Content-Length` + leitura limitada (15 MB); rejeitar cedo. |
| Tipo | Magic bytes (`%PDF`, `\x89PNG`, `\xFF\xD8`), não só extensão. |
| Imagem da sala | Só em `/api/orquestracao/salas/analisar-imagens`: PNG, JPG ou WebP por magic bytes, em memória, com a confirmação de sala vazia. |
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

A ampliação tem seus próprios testes:

| Arquivo | O que cobra |
| :--- | :--- |
| `test_persistence.py` | Folha aprovada reaberta após reiniciar no mesmo banco; regras de folhas e atividades; intenção, encontro e materiais preservados; texto do professor pseudonimizado antes de gravar. |
| `test_post_lesson.py` | Relato falado vira sugestões de PEI sem vazar nome; regras do registro; validação do áudio antes da transcrição; texto pseudonimizado pode ser reenviado. |
| `test_synthetic_plans.py` | Pares sintéticos completos, sem dado pessoal, e cada caso inicia uma execução. |
| `test_student_portal.py`, `test_workspace.py` | Portal de prática; ficha do aluno e leitura de fotos da sala. |
| `test_shared_rules.py` | Conta de carteiras igual à do frontend. |
| `test_orquestracao_api.py` | Orquestração com cliente de modelo falso: turma, sala confirmada, aula até `CONCLUIDA`, SSE, exportações, BNCC e conferência de sala vazia; nenhum canário no que seria enviado ao provedor. |
| `test_auth.py` | Conta: cadastro, login e perfil; e-mail único sem diferenciar maiúsculas; mesma mensagem para e-mail inexistente e senha errada; senha e token guardados só como hash; sessão vencida recusada; logout e exclusão da conta; rotas da demonstração seguem abertas. |

---

## 8. Fora de escopo (MVP)

- Recuperação de senha, troca de e-mail, RBAC e sessões em vários dispositivos com revogação individual.
- Dados separados por conta: as turmas continuam compartilhadas na demo, e os endpoints de salas, alunos, aulas e simulações seguem abertos — a sessão identifica o professor, mas não é exigida por eles.
- Multi-tenant e billing.
- Fila distribuída (Redis/Celery) e jobs duráveis.
- WebSocket bidirecional.
- Migrações Alembic (schema criado no startup; no piloto, adotar).
- Armazenamento em nuvem (S3) para artefatos.
