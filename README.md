# Isaila

Isaila: teste a aula antes de dar a aula. Uma jornada de 2 minutos para o professor, com a sala desenhada em pixel art e o plano anotado página a página. O sistema pseudonimiza a prova e as observações localmente, extrai lacunas com evidência, executa um roleplay multi-agente da turma e devolve um plano slide a slide validado contra os recursos reais da sala.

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

Abra http://localhost:3000 (início) e use `Entrar` ou `Entrar sem cadastro`. Para cair direto na demonstração: http://localhost:3000/planejar?demo=1. A API fica em http://localhost:8000, o health em http://localhost:8000/health e o Swagger em http://localhost:8000/docs.

O `make dev` limpa `frontend/.next` antes de subir o Next, para evitar CSS stale de um build anterior. Para apontar o frontend para outra porta de API:

```sh
NEXT_PUBLIC_API_URL=http://127.0.0.1:8001 npm run dev --prefix frontend -- -H 127.0.0.1 -p 3001
```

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

No plano gratuito do Render a API dorme após 15 min sem visitas, leva cerca de 1 min para acordar e perde o SQLite a cada reinício — contas e sessões inclusive. O site publicado continua aberto pela demonstração (`Entrar sem cadastro`), e as contas usam só dados fictícios.

No mock, `MOCK_LATENCY_MS` define uma espera sintética por agente para o progresso SSE ficar visível. `make dev` e o compose usam 700 ms; com 0 a simulação responde na hora.

## Telas

- **`/` Início** — o que o Isaila faz, com a sala da aula de exemplo reagindo à régua dos 50 minutos (quem trava, onde o professor fica, o que vai no quadro), a mesma página comparada nas duas salas e os atalhos `Entrar`, `Testar a aula de exemplo` e `Entrar sem cadastro`.
- **`/entrar` Entrar** — login por e-mail e senha, com o caminho para `Criar cadastro`. Os jurados podem usar `Entrar sem cadastro` e abrir o planejamento na demonstração.
- **`/cadastro` Cadastro** — cria a conta (nome, e-mail, senha, função e dados opcionais da escola) e, com sessão ativa, edita o perfil. A senha é guardada só como hash; a conta fica no servidor.
- **`/planejar` Área de trabalho por turma** — barra lateral com as turmas e, na turma aberta, três etapas em ordem:
  1. **Contexto da sala** — fotos da sala vazia propõem o preenchimento (janelas, quadro, piso, luz e reflexo); o professor revisa mobiliário, recursos e ambiente e salva. O mapa 2D da sala acompanha cada campo.
  2. **Alunos** — cadastro e edição de quem é acompanhado de perto (nome, já faz bem, barreiras, apoios que funcionam, adicionais), com a conferência de privacidade antes de salvar. Cada aluno ganha uma carteira no mapa e pode mudar de lugar.
  3. **Simular aula** — fica bloqueada até a sala estar salva e haver ao menos um aluno. O teste anima o mapa com os eventos SSE reais e, pronto o plano, passa a aula página a página. A saída vem em três blocos: **Plano de aula**, **Parecer da turma** e **Materiais** (com o PEI de cada aluno).

  Sem turma cadastrada, a tela mostra só o cadastro da primeira turma. As turmas `cls_restrita` e `cls_completa` aparecem como exemplos e já vêm liberadas. Mudar a sala depois de um teste oferece `Ajustar o plano à nova sala` (`judge_only`) ou `Testar do zero na nova sala` (`full`).

Tempos, custo, regras aplicadas e fingerprint ficam no painel "Bastidores do teste", no fim do plano. `/planejar?bastidores=1` abre o painel na chegada, útil no pitch.

A URL do planejamento guarda `?classroom=...&lesson=...`. Recarregar mantém sala e aula; o plano não é persistido na URL.

## API principal

| Etapa | Requisição |
| :--- | :--- |
| Criar conta / entrar | `POST /api/auth/register`, `POST /api/auth/login` |
| Perfil da conta | `GET/PUT/DELETE /api/auth/me`, `POST /api/auth/logout` (`Authorization: Bearer`) |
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
frontend/src/       app (/, /entrar, /cadastro, /planejar), components (landing/auth/cadastro/plan/room/workspace/simulation/ui), lib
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

Sem recuperação de senha, multi-tenant (as turmas ainda são compartilhadas), OCR de manuscrito, NER `lg`, redação de imagem, editor de slides ou app mobile. O mock não mede qualidade semântica real; `helpfulness` exige revisão humana. Antes de piloto com dados reais: DPA, DPIA, base legal e retenção.
