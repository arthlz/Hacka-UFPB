# Spec 00 — Arquitetura Geral, Contratos e Máquina de Estados

> **Status:** acordo inicial obrigatório. Nenhuma camada avança sem os schemas desta spec congelados.
> **Objetivo:** permitir desenvolvimento paralelo (frontend, backend, IA) por meio de contratos JSON tipados, com um caminho claro do upload do professor até o plano adaptado.

---

## 1. Estilo arquitetural

**Monólito modular** com 5 camadas desacopladas por contratos. Não há microsserviços no MVP: o custo operacional não se paga em 1 dia, e a demo precisa de um único processo.

```text
┌──────────────────────────────────────────────────────────────────────┐
│ Frontend Next.js (App Router)                                        │
│  REST (JSON/Multipart)  +  SSE (/events)                             │
└───────────────────────────────┬──────────────────────────────────────┘
                                │
┌───────────────────────────────▼──────────────────────────────────────┐
│ API FastAPI (monólito)                                               │
│  ├─ validação de entrada, upload seguro, CORS, rate limit            │
│  ├─ orquestração de jobs em background (asyncio)                     │
│  └─ SSE broker por simulation_id                                     │
│                                                                      │
│  ┌──────────────────┐   ┌──────────────────┐   ┌─────────────────┐  │
│  │ 1. Privacy Gate  │   │ 2. Motor Multi-  │   │ 3. Persistência │  │
│  │    (CPU local)   │──►│    Agente        │──►│    SQLite       │  │
│  │  extração+scrub  │   │  gap→roleplay→   │   │  + auditoria    │  │
│  │  redação imagem  │   │  juiz+constraints│   │  + eventos      │  │
│  └──────────────────┘   └────────┬─────────┘   └─────────────────┘  │
│                                  │                                   │
│  ┌───────────────────────────────▼───────────────────────────────┐  │
│  │ 4. Provider LLM abstrato (gemini | openai | anthropic | mock) │  │
│  │    structured output + retry + circuit breaker + budget guard │  │
│  └───────────────────────────────────────────────────────────────┘  │
│                                                                      │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │ 5. Observabilidade: logs redigidos, métricas, trace_id        │  │
│  └───────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────────┘
```

### Por que este desenho

| Decisão | Alternativa descartada | Motivo |
| :--- | :--- | :--- |
| Monólito modular | Microsserviços | 1 dia de hack; um deploy, um log, um banco. |
| SSE | WebSocket | Unidirecional, nativo no browser, sem handshake extra. |
| SQLite | Postgres | Zero infra; JSON columns cobrem o domínio. |
| Contratos Pydantic primeiro | Código primeiro | Frontend e IA trabalham em paralelo com fixtures. |
| Provider abstrato | SDK de um único fornecedor | Resiliência de demo e liberdade de custo. |
| Constraints em Python puro | Só prompt | Determinismo, teste unitário e prova para a banca. |

---

## 2. Topologia do monorepo

```text
Hacka-UFPB/
├── README.md                       # como rodar, testar e publicar
├── AGENTS.md                       # comandos de verificação e invariantes
├── DECISIONS.md                    # registro de decisões
├── Makefile                        # install, dev, test, fixtures, demo, eval, audio, aluno
├── docker-compose.yml              # backend :8000 + frontend :3000
├── render.yaml                     # API no Render (Blueprint)
├── ruff.toml                       # regras de lint fixadas
├── .github/workflows/ci.yml        # lint, testes, typecheck, build e avaliação
├── specs/
│   ├── 00-arquitetura-e-contratos.md
│   ├── 01-privacy-gate-lgpd.md
│   ├── 02-motor-multi-agente.md
│   ├── 03-backend-api-e-persistencia.md
│   ├── 04-frontend-web.md
│   ├── 05-dados-teste-e-verificacao.md
│   ├── 06-produto-pitch-e-impacto.md
│   ├── 07-seguranca-e-prompt-injection.md
│   ├── 08-observabilidade-e-operacao.md
│   ├── 09-plano-de-execucao-hackathon.md
│   ├── 10-planejamento-inclusivo-e-materiais.md
│   └── GLOSSARY.md
├── docs/
│   ├── guia-submissao-aula.md      # passo a passo do professor
│   ├── roteiro-demo.md             # demo de 4 minutos e Plano B
│   ├── verificacao-final.md        # o que foi rodado e o que ficou pendente
│   └── portal-aluno.md             # portal de prática do aluno
├── fixtures/                       # dados fictícios versionados
│   ├── README.md
│   ├── presets.json                # 2 salas, 3 alunos e o texto da demo ao vivo
│   ├── lesson_pages.json           # as 6 páginas da aula de exemplo
│   ├── pii_canaries.json           # sentinelas que nunca podem vazar
│   ├── injection_fixtures.json     # trechos hostis (Spec 07)
│   ├── planos_sinteticos.json      # pares de planos para revisão pedagógica
│   └── seat_grid.json              # conta de carteiras conferida nos dois lados
├── outputs/
│   └── eval_report.md              # gerado por scripts/eval.py
├── scripts/
│   ├── make_fixtures.py            # gera os dois PDFs sintéticos em fixtures/
│   ├── domain_types.py             # regera frontend/src/types/domain.ts
│   ├── demo.py                     # jornada completa pela API pública
│   ├── eval.py                     # golden set mínimo em mock
│   ├── room_assets.py              # sprites leves a partir de imagens/
│   └── deploy.sh                   # Render + Vercel
├── imagens/                        # originais dos sprites da sala
├── pei-sandbox/                    # motor agêntico da Fase 1 (terminal, independente)
│   ├── pyproject.toml
│   ├── .env.example
│   ├── motor/                      # pipeline, agentes, Juiz, sala, validação e prompts
│   ├── data/                       # catálogo da BNCC e o caso equacoes_7ano
│   ├── scripts/smoke_test.py       # rodada real com as personas
│   └── tests/
├── backend/
│   ├── pyproject.toml
│   ├── Dockerfile
│   ├── .env.example
│   ├── app/
│   │   ├── main.py                 # app, lifespan, CORS, limite de requisições, /health e /metrics
│   │   ├── config.py               # Settings (pydantic-settings)
│   │   ├── common.py               # IDs, horário, hash e ApiProblem
│   │   ├── student_portal.py       # servidor separado do portal do aluno (:8010)
│   │   ├── portal/                 # HTML, JS e CSS do portal do aluno
│   │   ├── schemas/                # contratos canônicos (fonte da verdade)
│   │   │   ├── base.py             # BaseModel com extra="forbid"
│   │   │   ├── common.py           # enums, erros, eventos, IDs
│   │   │   ├── classroom.py
│   │   │   ├── privacy.py
│   │   │   ├── student.py
│   │   │   ├── lesson.py
│   │   │   ├── simulation.py
│   │   │   ├── planning.py         # intenção, encontro, mapa, atividades e folhas
│   │   │   ├── post_lesson.py      # registro pós-aula e sugestões de PEI
│   │   │   ├── room.py             # leitura das fotos da sala
│   │   │   └── auth.py             # conta e sessão do professor
│   │   ├── db/
│   │   │   ├── database.py         # conexão e criação das tabelas no startup
│   │   │   ├── repositories.py     # regras de mapa, materiais, folhas e pós-aula
│   │   │   ├── practice.py         # links e tentativas do portal do aluno
│   │   │   └── seed.py
│   │   ├── privacy_gate/
│   │   │   ├── pdf_extractor.py
│   │   │   ├── anonymizer.py       # scrub por regex e regras de contexto
│   │   │   ├── lexicon.py          # léxico local no lugar do NER
│   │   │   ├── alias_registry.py
│   │   │   ├── untrusted.py        # neutraliza texto que imita instrução
│   │   │   ├── audio.py            # relato falado, transcrito no servidor
│   │   │   └── service.py          # prévia de privacidade e auditoria
│   │   ├── agents/                 # Avaliação da aula de /planejar (mock determinístico)
│   │   │   ├── router.py           # provider mock e métricas de chamada
│   │   │   ├── mock_agents.py      # gêmeos, Agente Turma e Juiz por regras
│   │   │   ├── gap_extractor.py    # lacunas a partir da prova
│   │   │   ├── teacher_profile.py  # perfil escrito pelo professor
│   │   │   ├── room_reader.py      # leitura das fotos e conta de carteiras
│   │   │   ├── post_lesson.py      # sugestões de PEI do pós-aula
│   │   │   ├── practice.py         # trilha do portal do aluno
│   │   │   ├── constraints.py      # motor puro de Hard Constraints
│   │   │   ├── orchestrator.py     # execução da simulação
│   │   │   └── jobs.py             # tarefas em segundo plano e eventos SSE
│   │   ├── orquestracao/           # motor real de Criar plano de aula e de /orquestrar (DeepSeek/OpenRouter)
│   │   │   ├── servico.py          # jobs em background + SSE
│   │   │   ├── llm.py              # cliente DeepSeek/OpenRouter e teto de gasto
│   │   │   ├── etapas.py           # visão, estruturação, rodadas, Juiz e slides
│   │   │   ├── classroom.py        # geometria e atrito por código
│   │   │   ├── validacao.py        # validações determinísticas
│   │   │   ├── inclusao.py         # regras de inclusão do plano, conferidas por código
│   │   │   ├── bncc.py             # catálogo BNCC local (bncc/matematica.json)
│   │   │   ├── exportador.py       # plano em Markdown e PDF e roteiro de slides
│   │   │   ├── schemas.py          # contratos próprios
│   │   │   └── prompts/
│   │   ├── api/
│   │   │   ├── auth.py             # /api/auth
│   │   │   ├── classrooms.py       # /api/classrooms
│   │   │   ├── students.py         # /api/students
│   │   │   ├── lessons.py          # /api/lessons
│   │   │   ├── simulations.py      # /api/simulations
│   │   │   ├── planning.py         # mapa da sala, atividades e folhas
│   │   │   ├── post_lesson.py      # registro pós-aula e PEI
│   │   │   ├── practice.py         # /api/practice-links (chave docente)
│   │   │   ├── orquestracao.py     # /api/orquestracao
│   │   │   ├── storage.py          # busca de registros e idempotência
│   │   │   ├── body_limit.py       # limite do corpo da requisição
│   │   │   └── rate_limit.py
│   │   └── observability/
│   │       ├── logging.py
│   │       └── metrics.py
│   └── tests/
│       ├── conftest.py
│       ├── test_contracts.py
│       ├── test_privacy_gate.py
│       ├── test_prompt_injection.py
│       ├── test_gap_extractor.py
│       ├── test_hard_constraints.py
│       ├── test_pipeline_e2e.py
│       ├── test_observability.py
│       ├── test_persistence.py
│       ├── test_post_lesson.py
│       ├── test_synthetic_plans.py
│       ├── test_workspace.py
│       ├── test_shared_rules.py
│       ├── test_student_portal.py
│       ├── test_orquestracao_api.py
│       └── test_auth.py
└── frontend/
    ├── package.json
    ├── Dockerfile
    ├── tailwind.config.ts          # cores semânticas do design system
    ├── vitest.config.mts
    ├── public/
    │   ├── prova-exemplo.pdf       # prova fictícia da demo
    │   └── sala/                   # sprites leves do mapa da sala
    └── src/
        ├── app/
        │   ├── layout.tsx
        │   ├── globals.css
        │   ├── page.tsx            # início
        │   ├── entrar/             # login
        │   ├── cadastro/           # criar conta ou editar o perfil
        │   ├── planejar/           # área de trabalho por turma
        │   ├── orquestrar/         # orquestração agêntica
        │   └── ajuda/              # guia do professor
        ├── types/domain.ts         # espelho dos schemas, gerado por script
        ├── lib/
        │   ├── api.ts              # cliente tipado da API
        │   ├── orquestracaoApi.ts  # cliente tipado de /api/orquestracao
        │   ├── orquestracaoDeTurma.ts # leva sala e alunos da turma à orquestração
        │   ├── teacher.ts          # sessão, conta e atalho de demonstração
        │   ├── studentNames.ts     # nomes dos alunos, só no navegador
        │   ├── cofreNomes.ts       # idem, para as turmas orquestradas
        │   ├── workspace.ts        # estado e URL da área de trabalho
        │   ├── useTurma.ts
        │   ├── useLessonRun.ts
        │   ├── useSimulationStream.ts
        │   ├── room.ts             # mapa da sala e conta de carteiras
        │   ├── sceneState.ts
        │   ├── photo.ts            # medidas da foto, feitas no navegador
        │   ├── atritoEspacial.ts
        │   ├── plan.ts
        │   ├── labels.ts           # vocabulário do professor
        │   ├── sample.ts           # recorte do mock para a página inicial
        │   ├── demo.ts
        │   ├── exemploOrquestracao.ts
        │   ├── cn.ts
        │   └── __tests__/          # Vitest da lógica pura
        └── components/
            ├── SiteHeader.tsx
            ├── ServiceStatus.tsx
            ├── ReadingToggle.tsx
            ├── auth/
            ├── cadastro/
            ├── landing/
            ├── workspace/          # sala, alunos, criar plano, avaliação, materiais e pós-aula
            ├── room/               # cena 2D da sala
            ├── plan/
            ├── simulation/
            ├── orquestracao/
            ├── classroom/          # jornada anterior; nenhuma tela atual os monta
            ├── students/           # jornada anterior; nenhuma tela atual os monta
            └── ui/
```

Fora do Git: `.venv/`, `node_modules/`, `data/` (o SQLite), `backend/.env`, `pei-sandbox/out/` e os dois PDFs de `fixtures/` (`aula_matematica_6slides.pdf` e `prova_corrigida_com_pii.pdf`), que `make fixtures` gera.

A árvore acima é a do código. Do desenho original não existem `privacy_gate/image_redactor.py`, `db/models.py`, `api/deps.py`, `api/health.py` nem os agentes em arquivos separados (`student_agent.py`, `class_agent.py`, `judge_agent.py`): os três ficam em `agents/mock_agents.py` e a saúde, em `main.py`. As Specs 01 e 02 ainda os descrevem como desenho.

---

## 3. Convenções transversais

| Tema | Regra |
| :--- | :--- |
| **IDs** | Prefixados e opacos: `cls_`, `stu_`, `les_`, `sim_`, `aud_`, `evt_`; na ampliação, `act_` (atividade), `sht_` (folha), `plr_` (registro pós-aula) e `pei_` (sugestão de PEI). Nunca usar nome de aluno como ID. |
| **Timestamps** | UTC ISO-8601 com `Z` (`2026-11-28T14:03:00Z`). |
| **Versão de contrato** | Campo `schema_version: "1.0"` em todo payload de topo. Mudança incompatível → `2.0`. |
| **Enums** | `UPPER_SNAKE_CASE` para valores de domínio; `lower_snake_case` para recursos. |
| **Nulos** | Ausência de dado é `null` explícito; nunca string vazia com significado ambíguo. |
| **Texto do usuário** | Sempre tratado como não confiável (Spec 07). |
| **Erros** | Envelope único `ApiError` (abaixo); nunca stack trace para o cliente. |
| **Dinheiro** | `float` apenas para exibição; cálculo interno em `Decimal` quando disponível. |
| **Tempo** | Latências em `ms` (`float`); durações pedagógicas em minutos (`int`). |

### 3.1 Envelope de erro

```python
class ApiError(BaseModel):
    schema_version: str = "1.0"
    code: str                  # ex.: "PRIVACY_GATE_FAILED", "LESSON_TOO_LARGE"
    message: str               # pt-BR, acionável para o professor
    details: dict | None = None
    request_id: str
    retryable: bool = False
```

Códigos canônicos: `VALIDATION_ERROR`, `NOT_FOUND`, `CONFLICT`, `PAYLOAD_TOO_LARGE`, `UNSUPPORTED_MEDIA_TYPE`, `PRIVACY_GATE_FAILED`, `LLM_UNAVAILABLE`, `LLM_TIMEOUT`, `SCHEMA_VALIDATION_FAILED`, `CONSTRAINT_REPAIR_FAILED`, `SIMULATION_NOT_FOUND`, `RATE_LIMITED`, `INTERNAL_ERROR`. A Spec 03 acrescenta `PRIVACY_REVIEW_REQUIRED`, `LESSON_TOO_MANY_PAGES`, `ROOM_PHOTO_HAS_PEOPLE` e `TRANSCRIBER_UNAVAILABLE`.

### 3.2 Envelope de evento SSE

> `SimulationStatus` é definido em `schemas/common.py`, junto com o envelope, para evitar import circular. O bloco da seção 4.5 o replica apenas por legibilidade.

```python
class SimulationEventType(str, Enum):
    STATUS_CHANGED = "STATUS_CHANGED"
    AGENT_COMPLETED = "AGENT_COMPLETED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    HEARTBEAT = "HEARTBEAT"

class SimulationEvent(BaseModel):
    schema_version: str = "1.0"
    event_id: str                 # evt_...; usado em Last-Event-ID
    simulation_id: str
    type: SimulationEventType
    status: SimulationStatus
    progress_pct: int = Field(ge=0, le=100)
    message: str                  # pt-BR, exibível na UI
    agent: str | None = None      # ex.: "student:stu_tea"
    payload: dict = Field(default_factory=dict)
    emitted_at: str               # ISO-8601 UTC
```

O frame SSE usa `event: <type>` e `id: <event_id>`, com `data:` contendo o JSON acima.

---

## 4. Contratos canônicos de domínio

> Fonte da verdade: `backend/app/schemas/*.py`. O frontend espelha em `src/types/domain.ts`. Qualquer divergência é bug de contrato.

### 4.1 Contexto da sala (`schemas/classroom.py`)

```python
from enum import Enum
from pydantic import BaseModel, Field

class NoiseLevel(str, Enum):
    LOW = "low"
    MODERATE = "moderate"
    HIGH = "high"

class ClassroomResource(str, Enum):
    WHITEBOARD = "whiteboard"
    PRINTED_HANDOUTS = "printed_handouts"
    PROJECTOR = "projector"
    INTERNET = "internet"
    INDIVIDUAL_TABLETS = "individual_tablets"
    AUDIO_SYSTEM = "audio_system"

class ClassroomContext(BaseModel):
    schema_version: str = "1.0"
    id: str
    name: str
    grade_level: str                              # "8º Ano EF"
    subject: str                                  # "Matemática"
    duration_minutes: int = Field(ge=15, le=180)  # padrão 50
    student_count: int = Field(ge=1, le=60)       # padrão 38
    noise_level: NoiseLevel = NoiseLevel.HIGH
    available_resources: list[ClassroomResource]
    teaching_assistant_present: bool = False
    notes: str = ""
    is_preset: bool = False

    def constraint_fingerprint(self) -> str:
        """Hash estável dos campos que afetam o Juiz. Usado em cache/switch-context."""
        ...
```

**Regra:** `constraint_fingerprint()` inclui `duration_minutes`, `student_count`, `noise_level`, `available_resources` (ordenados), `teaching_assistant_present`. Não inclui `name` nem `notes`.

### 4.2 Privacidade (`schemas/privacy.py`)

```python
from typing import Literal
from pydantic import BaseModel, Field

PiiType = Literal[
    "PERSON", "CPF", "SCHOOL_ID", "EMAIL", "PHONE",
    "ORG", "ADDRESS", "DATE_OF_BIRTH", "OTHER",
]

class PiiEntityMatch(BaseModel):
    entity_type: PiiType
    detector: Literal["regex", "ner", "context_rule", "manual"]
    confidence: float = Field(ge=0.0, le=1.0)
    original_span: tuple[int, int]     # offsets no texto de entrada
    sanitized_span: tuple[int, int]    # offsets no texto sanitizado
    masked_preview: str                # "Ma*** Si***" (nunca o valor cru)
    replacement_token: str             # "[ALUNO_A]", "[CPF_REMOVIDO]"

class AnonymizationResult(BaseModel):
    schema_version: str = "1.0"
    audit_id: str                      # aud_...
    mode: Literal["fast_regex", "full_ner"]
    sanitized_text: str
    entities_removed: list[PiiEntityMatch]
    entity_counts: dict[str, int]      # {"PERSON": 2, "CPF": 1}
    token_map_hash: str                # SHA-256 do mapa de aliases (não reversível no retorno)
    latency_ms: float
    latency_breakdown: dict[str, float]  # {"extract": 3.1, "regex": 1.2, "ner": 41.0}
    residual_risk_notes: list[str]     # ex.: "Possível nome manuscrito em imagem"
    requires_human_review: bool
```

**Mudança importante:** não existe `preview_original_redacted` com texto cru. A UI recebe apenas `masked_preview` por entidade e reconstrói o diff localmente com os spans. Isso evita que o próprio payload de auditoria vire vazamento.

### 4.3 Aluno e lacunas (`schemas/student.py`)

```python
from typing import Literal
from pydantic import BaseModel, Field

BarrierType = Literal[
    "PREREQUISITE_GAP", "TEXT_COMPREHENSION",
    "WORKING_MEMORY", "SENSORY_OVERLOAD", "ATTENTION_REGULATION",
]
Severity = Literal["HIGH", "MEDIUM", "LOW"]

class EvidenceRef(BaseModel):
    source: Literal["exam", "teacher_observation", "lesson"]
    question_id: str | None = None     # "Q3"
    page_index: int | None = None      # 1-based
    excerpt: str                       # trecho JÁ sanitizado, curto
    note: str = ""

class ErrorPattern(BaseModel):
    topic: str
    barrier_type: BarrierType
    severity: Severity
    evidence: list[EvidenceRef] = Field(min_length=1)
    confidence: float = Field(ge=0.0, le=1.0)

class TechnicalGapMap(BaseModel):
    schema_version: str = "1.0"
    mastered_skills: list[str]
    error_patterns: list[ErrorPattern]
    recommended_scaffolding: list[str] = Field(min_length=2, max_length=4)
    source_exam_id: str | None = None
    extraction_notes: list[str] = []   # limitações, dúvidas, baixa legibilidade

class StudentProfile(BaseModel):
    schema_version: str = "1.0"
    id: str
    classroom_id: str | None = None    # None = preset compartilhado entre salas
    pseudonym: str                     # "[ALUNO_A]"
    display_label: str                 # "Aluno A — TEA Nível 1"
    cognitive_profile: str             # "TEA Nível 1", "Dislexia", "Defasagem"
    teacher_observations: str          # já sanitizada
    sensory_triggers: list[str] = []
    gap_map: TechnicalGapMap
    data_origin: Literal["preset", "teacher_input"] = "preset"
    is_preset: bool = True
    created_at: str
```

**Regra de honestidade:** `confidence < 0.6` em um `ErrorPattern` obriga `extraction_notes` a explicar a limitação. O agente nunca converte baixa legibilidade em diagnóstico.

### 4.4 Material didático (`schemas/lesson.py`)

```python
from typing import Literal
from pydantic import BaseModel, Field

class LessonPage(BaseModel):
    page_index: int = Field(ge=1)
    title_guess: str
    sanitized_text: str
    word_count: int
    has_dense_text: bool               # word_count > 90
    has_exercises: bool
    has_images: bool = False
    extraction_method: Literal["pymupdf", "pdfplumber", "ocr", "manual"]
    text_quality: Literal["GOOD", "PARTIAL", "POOR"]
    content_hash: str                  # SHA-256 do texto sanitizado

class LessonDocument(BaseModel):
    schema_version: str = "1.0"
    id: str
    filename: str
    total_pages: int
    pages: list[LessonPage]
    anonymization_audit_id: str | None = None
    created_at: str
```

### 4.5 Simulação e saída do Juiz (`schemas/simulation.py`)

```python
from enum import Enum
from pydantic import BaseModel, Field

from .classroom import ClassroomResource
from .student import EvidenceRef, Severity

# SimulationStatus vive em schemas/common.py (usado também pelo envelope de evento).
# Replicado aqui apenas para leitura.

class SimulationStatus(str, Enum):
    CREATED = "CREATED"
    ANONYMIZING = "ANONYMIZING"
    SIMULATING_PARALLEL = "SIMULATING_PARALLEL"
    JUDGING_CONSTRAINTS = "JUDGING_CONSTRAINTS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"

class FrictionSeverity(str, Enum):
    BLOCKER = "BLOCKER"
    FRICTION = "FRICTION"
    OK = "OK"

class PageFrictionPoint(BaseModel):
    page_index: int
    severity: FrictionSeverity
    barrier_category: str
    why_it_breaks: str
    linked_exam_evidence: EvidenceRef | None = None
    internal_monologue_quote: str = Field(max_length=140)
    confidence: float = Field(ge=0.0, le=1.0)

class StudentSimulationFeedback(BaseModel):
    schema_version: str = "1.0"
    student_id: str
    pseudonym: str
    cognitive_profile: str
    overall_risk: Severity
    friction_points: list[PageFrictionPoint]
    latency_ms: float
    is_fallback: bool = False

class ClassAgentFeedback(BaseModel):
    schema_version: str = "1.0"
    bncc_alignment_notes: str
    estimated_pace_minutes: int
    collective_bottlenecks: list[str]
    pages_at_risk: list[int] = []
    latency_ms: float
    is_fallback: bool = False

class MicroAdaptation(BaseModel):
    id: str                            # "ma_3_1"
    page_index: int
    target_pseudonyms: list[str]       # ["[ALUNO_A]"] ou ["TURMA"]
    action_title: str
    concrete_instruction: str          # passo a passo executável
    uses_only_allowed_resources: bool
    required_resources: list[ClassroomResource]
    estimated_extra_prep_minutes: int = Field(ge=0)
    priority: Literal["MUST", "SHOULD", "NICE"] = "SHOULD"
    success_criterion: str = ""        # como o professor sabe que funcionou
    fallback_if_unavailable: str = ""  # plano B com recursos garantidos

class ConstraintViolation(BaseModel):
    rule_id: str                       # "NO_INTERNET_APPS"
    adaptation_id: str | None = None
    detail: str
    action: Literal["rejected", "repaired", "flagged"]

class PageJudgeSummary(BaseModel):
    page_index: int
    original_excerpt: str              # sanitizado, curto
    risk_level: Severity
    blocked_students: list[str]        # pseudônimos
    adapted_plan_for_page: str
    micro_adaptations: list[MicroAdaptation]
    assumptions: list[str] = []        # o que o Juiz assumiu, explícito

class SimulationTelemetry(BaseModel):
    schema_version: str = "1.0"
    total_latency_ms: float
    anonymization_ms: float
    parallel_roleplay_ms: float
    judge_ms: float
    total_input_tokens: int
    total_output_tokens: int
    by_tier: dict[str, dict]           # {"fast_text": {"calls": 5, "tokens_in": ...}}
    cache_hits: int = 0
    estimated_cost_usd: float
    estimated_cost_brl: float
    usd_to_brl: float
    is_fallback: bool = False
    provider: str = "mock"

class JudgeSynthesisOutput(BaseModel):
    schema_version: str = "1.0"
    simulation_id: str
    classroom_context_id: str
    context_fingerprint: str
    hard_constraints_applied: list[str]      # rule_ids
    rejected_utopian_ideas: list[str]
    constraint_violations: list[ConstraintViolation] = []
    consolidated_lesson_plan: str
    plan_total_minutes: int
    page_by_page_plan: list[PageJudgeSummary]
    living_pei_updates: dict[str, list[str]] # {"[ALUNO_A]": ["..."]}
    reused_parallel_feedback: bool = False
    disclaimer: str = (
        "Sugestões pedagógicas geradas por IA. Não constituem diagnóstico. "
        "Revisão e decisão final são do professor."
    )
    telemetry: SimulationTelemetry
```

### 4.6 Contratos da ampliação

Os modelos abaixo seguem as mesmas convenções e também são espelhados em `types/domain.ts`. O uso de cada um está na [Spec 10](10-planejamento-inclusivo-e-materiais.md) e as rotas na [Spec 03](03-backend-api-e-persistencia.md).

| Arquivo | Modelos | Para quê |
| :--- | :--- | :--- |
| `schemas/planning.py` | `PedagogicalIntent`, `EncounterSetup`, `EncounterSnapshot`, `RoomMap`, `ClassroomLayout`, `MaterialUse`, `Activity`, `SheetVersion`, `StudentSheetCopy` | Intenção da aula, ajustes do encontro, mapa da sala, papel de cada material, atividades e folhas. |
| `schemas/post_lesson.py` | `PostLessonRecord`, `AdaptationOutcome`, `StudentParticipation`, `PeiSuggestion`, `Transcript` | Registro pós-aula e sugestões para o PEI. |
| `schemas/room.py` | `PhotoSignals`, `RoomFeatures`, `RoomReading` | Leitura das fotos da sala vazia. |

`SheetVersion.content` e `RoomMap.canvas` são objetos livres: o servidor guarda, versiona e protege, sem interpretar o formato.

---

## 5. Máquina de estados

```text
                 ┌──────────────┐
                 │   CREATED    │
                 └──────┬───────┘
                        │ upload/privacy
                 ┌──────▼───────┐
                 │ ANONYMIZING  │──── falha ──► FAILED
                 └──────┬───────┘
                        │ texto/imagens liberados
                 ┌──────▼──────────────┐
                 │ SIMULATING_PARALLEL │──── falha parcial tolerada
                 └──────┬──────────────┘
                        │ feedbacks agregados
                 ┌──────▼─────────────────┐
                 │ JUDGING_CONSTRAINTS    │──── reparo esgotado ──► FAILED
                 └──────┬─────────────────┘
                        │ validação determinística OK
                 ┌──────▼───────┐
                 │  COMPLETED   │
                 └──────────────┘

Qualquer estado não-terminal pode ir para CANCELLED (ação do usuário ou timeout global).
```

### Regras de transição

| De | Para | Condição | Evento |
| :--- | :--- | :--- | :--- |
| `CREATED` | `ANONYMIZING` | job aceito | `STATUS_CHANGED` (10%) |
| `ANONYMIZING` | `SIMULATING_PARALLEL` | PII crítica ausente ou revisada | `STATUS_CHANGED` (30%) |
| `ANONYMIZING` | `FAILED` | falha de extração/scrub | `FAILED` |
| `SIMULATING_PARALLEL` | `JUDGING_CONSTRAINTS` | ≥1 feedback válido | `STATUS_CHANGED` (70%) |
| `SIMULATING_PARALLEL` | `FAILED` | todos os agentes falharam | `FAILED` |
| `JUDGING_CONSTRAINTS` | `COMPLETED` | schema válido + 0 violações abertas | `COMPLETED` (100%) |
| `JUDGING_CONSTRAINTS` | `FAILED` | reparo de constraints esgotado | `FAILED` |
| qualquer | `CANCELLED` | usuário/timeout | `STATUS_CHANGED` (100%) |

**Falha parcial:** se 1 de 4 agentes-aluno falhar, a simulação continua com 3 e registra `failed_agents` no payload final. A UI mostra um aviso discreto, não um erro fatal.

**Idempotência:** `POST /api/simulations/run` aceita `Idempotency-Key`. Repetir com a mesma chave e mesmo payload devolve o `simulation_id` existente.

---

## 6. Fluxo ponta a ponta

```text
Professor                Frontend                 API                     IA/Privacidade
   │                        │                      │                            │
   │ cola observação + PDF  │                      │                            │
   ├───────────────────────►│ POST preview-privacy │                            │
   │                        ├─────────────────────►│ PrivacyGate (local)        │
   │                        │◄─────────────────────┤ AnonymizationResult        │
   │ vê diff antes/depois   │                      │                            │
   │                        │                      │                            │
   │ salva aluno            ├─ POST /students ────►│ GapExtractor ─────────────►│
   │                        │◄─ 201 student+audit ─┤ TechnicalGapMap            │
   │                        │                      │                            │
   │ sobe aula              ├─ POST /lessons/upload►│ extract+scrub ────────────►│
   │                        │◄─ 201 lesson+audit ──┤                            │
   │                        │                      │                            │
   │ clica Simular          ├─ POST /simulations/run►│ 202 + events_url          │
   │                        ├─ GET /events (SSE) ─►│                            │
   │                        │                      ├─ class + students (gather)►│
   │                        │◄─ AGENT_COMPLETED ───┤                            │
   │                        │                      ├─ judge + constraints ─────►│
   │                        │◄─ COMPLETED ─────────┤ persiste                   │
   │                        │                      │                            │
   │ troca cenário          ├─ POST switch-context►│ reavalia (full/judge_only) │
   │                        │◄─ novo plano ────────┤                            │
```

---

## 7. Decisões arquiteturais (registro)

| ID | Decisão | Consequência | Reversível? |
| :--- | :--- | :--- | :--- |
| ADR-01 | Contratos Pydantic como fonte da verdade | Frontend gera tipos a partir do schema (ou espelha manualmente) | Sim |
| ADR-02 | Privacy Gate no mesmo processo | Simplicidade; CPU compartilhada com a API | Sim (extrair depois) |
| ADR-03 | Conta com senha para identificar o professor; rotas de turmas, alunos, aulas e simulações sem exigir sessão | A demonstração abre sem cadastro e a jornada de 2 min se mantém; dados ainda não são separados por conta, risco aceito e declarado | Sim |
| ADR-04 | Jobs em `asyncio` no processo | Sem fila externa; job perdido em restart | Sim (trocar por worker) |
| ADR-05 | Constraints em Python puro | Testável e auditável; prompt é só pré-filtro | Não (é o diferencial) |
| ADR-06 | Modo `mock` de primeira classe | Demo resiliente; testes sem rede | Não |
| ADR-07 | Pseudonimização em vez de "anonimização" | Honestidade jurídica; exige controles de retenção | Não |

---

## 8. Versionamento de contratos

- `schema_version` é obrigatório no topo de todo payload persistido ou trafegado.
- Campos novos são **aditivos** (default seguro). Remoção/renomeação exige bump de major.
- O frontend deve **ignorar campos desconhecidos** e nunca quebrar por adição.
- Fixtures de teste carregam a versão; um teste de contrato falha se o schema mudar sem atualização da fixture.

---

## 9. Definition of Done da camada de contratos

- [ ] `pytest backend/tests/test_contracts.py` valida serialização/deserialização de todas as fixtures.
- [ ] `types/domain.ts` compila e cobre 100% dos campos usados pela UI.
- [ ] Enums de status, severidade e recursos idênticos nos dois lados.
- [ ] Envelope de erro e de evento documentados com exemplo real.
- [ ] Nenhum campo persistido contém nome civil, CPF ou matrícula.
- [ ] `context_fingerprint()` tem teste com ordem de recursos permutada (hash estável).
