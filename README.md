# Simulador Agêntico de Sala de Aula

Uma jornada de 2 minutos para o professor testar a aula antes da aula. O sistema pseudonimiza a prova e as observações localmente, extrai lacunas com evidência, executa um roleplay multi-agente da turma e devolve um plano slide a slide validado contra os recursos reais da sala.

**Modo demonstração:** `LLM_PROVIDER=mock` roda a jornada inteira offline, sem chave e sem chamada externa.

**Prática do aluno:** [emitir um link individual, abrir o portal e acompanhar a atividade](docs/portal-aluno.md). O portal roda separado da API docente.

**Submeter uma aula:** [guia do professor para descrever a sala, cadastrar alunos e testar a aula](docs/guia-submissao-aula.md).

**Ampliação em andamento:** um plano por aula, com materiais por atividade. A API já guarda a intenção da aula, os ajustes do encontro, as atividades e as folhas (base e versão personalizada, com aprovação do professor) e recebe o registro pós-aula por texto ou fala, que vira sugestões para o PEI. As telas de materiais e de pós-aula estão em construção; por enquanto esses fluxos são usados pela API. [Entradas, saídas e exemplos](specs/10-planejamento-inclusivo-e-materiais.md) · [Registro de decisões](DECISIONS.md)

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

Abra http://localhost:3000 (início) ou http://localhost:3000/planejar. A API fica em http://localhost:8000, o health em http://localhost:8000/health e o Swagger em http://localhost:8000/docs.

O `make dev` limpa `frontend/.next` antes de subir o Next, para evitar CSS stale de um build anterior. Para apontar o frontend para outra porta de API:

```sh
NEXT_PUBLIC_API_URL=http://127.0.0.1:8001 npm run dev --prefix frontend -- -H 127.0.0.1 -p 3001
```

Dois comandos opcionais:

```sh
make audio      # relato pós-aula falado: instala o Whisper local e baixa o modelo (cerca de 460 MB, exige rede)
make aluno      # portal de prática do aluno em http://127.0.0.1:8010
```

Sem `make audio`, o envio de áudio responde `503 TRANSCRIBER_UNAVAILABLE` e o relato segue por texto. A imagem Docker não inclui o Whisper.

### Docker

```sh
docker compose up --build
```

Backend em `:8000`, frontend em `:3000`, dados em `./data`. O compose usa `LLM_PROVIDER=mock` e o healthcheck do backend.

### Publicar na internet

```sh
bash scripts/deploy.sh
```

O script conduz a publicação passo a passo: envia o branch, cria a API no Render pelo `render.yaml` (Docker, plano gratuito), publica o site na Vercel com a CLI e libera o endereço do site no CORS da API. Os logins nas duas contas são feitos por você no navegador. Os endereços ficam em `.deploy.env`; rode o script de novo para republicar o site.

No plano gratuito do Render a API dorme após 15 min sem visitas, leva cerca de 1 min para acordar e perde o SQLite a cada reinício. O site publicado é aberto e a API não tem login: use só dados fictícios.

No mock, `MOCK_LATENCY_MS` define uma espera sintética por agente para o progresso SSE ficar visível. `make dev` e o compose usam 700 ms; com 0 a simulação responde na hora.

## Telas

- **`/` Início** — o que o Simulador faz, com a aula de exemplo navegável pela régua dos 50 minutos, e os atalhos `Criar cadastro` e `Testar a aula de exemplo`.
- **`/cadastro` Cadastro** — professores e profissionais da educação informam nome, e-mail e função. O cadastro fica só no navegador (`localStorage`), sem conta nem senha, e não é exigido para planejar.
- **`/planejar` Área de trabalho por turma** — barra lateral com as turmas e, na turma aberta, três etapas em ordem:
  1. **Contexto da sala** — fotos da sala vazia propõem o preenchimento (janelas, quadro, piso, luz e reflexo); o professor revisa mobiliário, recursos e ambiente e salva. O mapa 2D da sala acompanha cada campo.
  2. **Alunos** — cadastro e edição de quem é acompanhado de perto (nome, já faz bem, barreiras, apoios que funcionam, adicionais), com a conferência de privacidade antes de salvar. Cada aluno ganha uma carteira no mapa e pode mudar de lugar.
  3. **Simular aula** — fica bloqueada até a sala estar salva e haver ao menos um aluno. O teste anima o mapa com os eventos SSE reais e, pronto o plano, passa a aula página a página. A saída vem em três blocos: **Plano de aula**, **Parecer da turma** e **Materiais** (com o PEI de cada aluno).

  Sem turma cadastrada, a tela mostra só o cadastro da primeira turma. As turmas `cls_restrita` e `cls_completa` aparecem como exemplos e já vêm liberadas. Mudar a sala depois de um teste oferece `Ajustar o plano à nova sala` (`judge_only`) ou `Testar do zero na nova sala` (`full`).

Tempos, custo, regras aplicadas e fingerprint ficam no painel "Bastidores do teste", no fim do plano. `/planejar?bastidores=1` abre o painel na chegada, útil no pitch.

A URL do planejamento guarda `?classroom=...&lesson=...&aba=...`. Recarregar mantém a turma, a aula e a etapa. Ao abrir uma turma sem teste em andamento, a tela traz de volta o último teste concluído dela, lido do banco.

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
| Histórico | `GET /api/simulations?classroom_id=...&lesson_id=...` |
| Editar ou remover aluno | `PUT/DELETE /api/students/{id}` |
| Mapa da sala | `GET/PUT /api/classrooms/{id}/layout`, `POST /api/classrooms/{id}/room-reading` (só a grade de claridade e cor da foto) |
| Operação | `GET /health`, `GET /metrics` |

`POST /api/simulations/run` também aceita `intent` (objetivo, habilidade, como observar a aprendizagem), `encounter` (presentes, tempo, ruído, apoio e recursos daquele dia) e `references` (outro documento ou uma folha aprovada). A execução guarda a sala efetiva do encontro; a sala habitual não muda.

Rotas ainda sem tela:

| Etapa | Requisição |
| :--- | :--- |
| Ver materiais de uma execução | `GET /api/simulations/{id}/materials` (`?status=APPROVED`) |
| Atividades | `GET/POST /api/simulations/{id}/activities`, `GET/DELETE /api/activities/{id}` |
| Folhas de uma atividade | `GET/POST /api/activities/{id}/sheets` (`Idempotency-Key`) |
| Editar, aprovar, remover folha | `GET/PUT/DELETE /api/sheets/{id}`, `POST /api/sheets/{id}/approve` |
| Cópia do estudante | `GET /api/sheets/{id}/student-copy` (só de versão aprovada) |
| Conferir o relato pós-aula | `POST /api/simulations/{id}/post-lesson/preview` (multipart: `account` ou `audio_file`) |
| Registro pós-aula | `POST/GET/DELETE /api/simulations/{id}/post-lesson` |
| Decidir sugestão de PEI | `POST /api/pei-suggestions/{id}/decision` |
| PEI aprovado do estudante | `GET /api/students/{id}/pei-updates` |
| Link de prática | `POST /api/practice-links`, `GET/DELETE /api/practice-links/{id}` (chave docente) |

Erros seguem o envelope `ApiError` com `code`, `message` em pt-BR, `request_id` e `retryable`. Limites: 60 req/min por IP e 10 uploads/min; excedeu, recebe `429 RATE_LIMITED`.

## Privacidade

- Nenhum texto cru de aluno, prova ou observação é enviado ao provider; somente `sanitized_text`.
- `masked_preview` de `PERSON` mostra no máximo duas letras por palavra (`Ma*** Co*** Li***`). Os demais tipos usam `***`.
- `masked_text` é o texto de entrada com os spans mascarados, usado no diff do frontend. Ele não é persistido na auditoria.
- Canários de `fixtures/pii_canaries.json` são varridos em testes, logs, banco, payload e exportações.
- A revisão humana bloqueia o envio quando há risco residual; material importado exige confirmação explícita.
- Material do aluno e material didático têm regras diferentes: na prova e na observação, todo nome desconhecido é mascarado; na aula, títulos e conceitos permanecem e personagens viram `[PESSOA_n]`.
- Tags que imitam instruções de sistema são neutralizadas na ingestão. Texto com formato de instrução é tratado como dado e não aparece nos campos de decisão do plano.
- O nome do aluno fica só no navegador do professor. O servidor guarda e mostra à IA o pseudônimo.
- No relato pós-aula, o áudio e a transcrição crua ficam só na memória da requisição. Quem é citado pelo nome vira `[PESSOA_n]` e não é ligado a nenhum perfil; o vínculo vem do pseudônimo ("aluno C") ou da lista de participação.
- A folha aprovada não muda mais, nem fora da API. A cópia do estudante sai sem evidências, observações e justificativa, que ficam na visão do professor.

## Testes e avaliação

```sh
make test       # pytest, ruff, typecheck e testes do frontend (Vitest)
make eval       # relatório em outputs/eval_report.md; sai com erro se algo reprovar
make demo       # jornada de API completa em mock, com a API no ar
```

O relatório de avaliação cobre schema, constraints, grounding, cobertura de páginas, gap recall, falsos bloqueios, latência, custo e canários. Cobre também o ciclo depois do plano: folha-base, versão personalizada, aprovação, cópia do estudante, registro pós-aula e decisão sobre o PEI.

Os testes do frontend cobrem a lógica de `frontend/src/lib` (rótulos, roteiro, mapa da sala). As telas são verificadas por typecheck e build. O GitHub Actions (`.github/workflows/ci.yml`) roda tudo isso a cada push em `main` e `develop` e em cada pull request.

## Observabilidade

- Logs JSON com `request_id`, `simulation_id`, status e latência; chaves sensíveis viram `[REDACTED]`.
- `GET /metrics` expõe contadores, histogramas (p50/p95) e gauge de conexões SSE.
- `GET /health` verifica SQLite, Privacy Gate e provider.
- Jobs órfãos no restart são marcados `FAILED`; cada falha carrega `code`, `message` e `retryable`.

## Estrutura

```text
backend/app/        API, schemas, privacy_gate, agents, db, observability
frontend/src/       app (/, /cadastro, /planejar), components (landing/cadastro/plan/room/workspace/simulation/ui), lib
frontend/public/sala/  sprites leves do mapa da sala, gerados de imagens/ por scripts/room_assets.py
fixtures/           PDFs e JSONs fictícios + canários
scripts/            fixtures, demo, eval, geração de tipos, sprites do mapa
specs/              fonte da verdade do produto
outputs/            eval_report.md
```

O seed traz `cls_restrita`, `cls_completa`, três alunos globais e `les_demo_mat`. Alunos criados ao vivo pertencem à sala de origem; presets são compartilhados.

## Time

- arthlz — integração, backend e frontend.
- Demais integrantes: preencher nome/contato antes da submissão.

## Limites declarados

Sem autenticação na API docente, multi-tenant, OCR de manuscrito, NER `lg`, redação de imagem, editor de slides ou app mobile. O mock não mede qualidade semântica real; `helpfulness` exige revisão humana. Antes de piloto com dados reais: DPA, DPIA, base legal e retenção.

- Os agentes são regras fixas. Nada gera sozinho o conteúdo das folhas, e o plano ainda não usa a intenção da aula nem o PEI aprovado.
- As telas de materiais e de pós-aula estão em construção.
- Só os links de prática expiram sozinhos. Os demais registros ficam até serem removidos.
- No Render gratuito o banco se perde a cada reinício, a imagem não tem o Whisper e o portal do aluno não é publicado.
