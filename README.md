# Isaila

> **Isaila, o Túnel de Vento Pedagógico:** o professor testa a aula **antes** da aula.

**Site publicado:** <https://isaila.vercel.app/>

**Repositório:** <https://github.com/arthlz/Hacka-UFPB>

---

## O que é

Um **gêmeo digital multi-agente** da sala de aula. O professor envia o material da aula (PDF) e o contexto da turma; réplicas digitais dos alunos e da turma **leem o material em paralelo**, o sistema valida cada sugestão contra as restrições reais da escola (tempo, lotação, recursos, ruído) e devolve um **plano página a página com micro-adaptações** — e o PEI de cada aluno acompanhado — em cerca de 2 minutos.

Não é um chatbot que escreve PEI genérico: é uma **simulação pré-aula** que mostra *onde a aula vai travar e o que fazer*, antes de o sinal bater.

São três caminhos no mesmo produto:

| Jornada | Tela | Motor | Rede |
| :--- | :--- | :--- | :--- |
| **Criar plano de aula** | `/planejar` → Criar plano de aula | **DeepSeek V4.1 Flash** real (estruturação, planejador, agentes-aluno, agente-turma e Juiz) | exige chave da OpenRouter |
| **Avaliar a aula** | `/planejar` → Avaliação da aula | Mock determinístico (regras fixas) | 100% offline, sem chave |
| **Orquestração isolada** | `/orquestrar` | O mesmo motor real, com a turma e a sala cadastradas na própria tela | exige chave da OpenRouter |

---

## Impacto

Na educação básica, estudantes neurodivergentes (TEA, TDAH, dislexia) e alunos que avançam de ciclo sem dominar pré-requisitos chegam a turmas regulares de **35–40 alunos** e travam nos primeiros minutos de uma aula que não foi desenhada para eles. O professor, diante de dezenas de estudantes, **não sabe quem travou, em que ponto do material, nem como ajustar** à infraestrutura da escola.

O impacto é medido **no problema**, não em "quantos PEIs a plataforma gerou":

| Indicador | Direção | Como medir no piloto |
| :--- | :--- | :--- |
| Conclusão de atividade em sala | ↑ | Observação estruturada + registro do professor |
| Reprovação/retenção | ↓ | Dados da secretaria, comparativo anual |
| Evasão | ↓ | Frequência e matrícula ativa no fim do período |
| Alunos que "travam nos 10 primeiros minutos" | ↓ | Protocolo rápido de observação |
| Tempo docente adaptando material | ↓ | Auto-registro semanal (minutos) |
| PEIs com adaptação executável | ↑ | Auditoria: % com ação concreta e recurso disponível |

**Custo:** ~**US$ 0,03** por aula simulada (≈ R$ 0,17); ≈ R$ 3,36 por professor/mês. O mock roda offline e custa zero.

---

## O que tem de inovador

1. **Túnel de vento pedagógico** — réplicas digitais da turma *estressam* o material em paralelo antes da aula real.
2. **Privacidade por design (LGPD)** — um *Privacy Gate* local pseudonimiza nomes, CPFs, matrículas e instituições **antes** de qualquer chamada de IA; o nome do aluno fica só no navegador do professor.
3. **Grounding físico determinístico** — *hard constraints* em Python (não só prompt) vetam sugestões impraticáveis: sem internet → nada que dependa de internet; sem projetor → nada projetado; 50 min → o plano não estoura o tempo.
4. **Evidência, não opinião** — lacunas extraídas de provas corrigidas; toda adaptação mostra alvo, recurso e critério de sucesso; sem evidência, o sistema diz que não sabe.
5. **Orquestração multi-agente com Juiz** — agentes-aluno e agente-turma produzem pareceres em paralelo e réplica em mural; o Juiz concilia e decide plano, vetos, micro-adaptações e assentos sobre a planta da sala.

---

## Aplicação na vida real

- **Professor regente:** entra em sala sabendo onde a turma trava e com adaptações executáveis (Para / Usa / Deu certo se / Se não der), em ~2 minutos.
- **AEE e coordenação:** PEI com adaptação concreta, rastreável e exportável — não um formulário burocrático.
- **Rede pública (B2G):** reduz reprovação e evasão **sem comprar hardware** — usa só o que a sala já tem.
- **Piloto previsto:** 2 escolas, 20 professores, ~600 alunos, com DPA/DPIA formalizados e medição pré/pós.

---

## Ferramentas, modelos e APIs

**Stack**

- **Backend:** FastAPI + Pydantic v2 + SQLite (`aiosqlite`), jobs em `asyncio`, SSE para progresso ao vivo.
- **Frontend:** Next.js 15 (App Router) + React 19 + TypeScript + Tailwind CSS + Lucide.
- **Privacidade:** Privacy Gate local (regex + regras contextuais + canários de CI) e PyMuPDF para extrair texto de PDF.
- **Qualidade:** pytest, ruff, Vitest, typecheck TypeScript e GitHub Actions (`.github/workflows/ci.yml`).

**Modelos e APIs**

- **DeepSeek V4.1 Flash** (`deepseek/deepseek-v4.1-flash-1017`) via **OpenRouter** (API compatível com OpenAI) — usado em todos os papéis da orquestração: visão da sala, estruturação de alunos/turma, planejador, agentes-aluno, agente-turma e Juiz.
- **Whisper local** (`faster-whisper`) — transcreve o relato pós-aula falado no próprio servidor.
- **Provider mock determinístico** — provider completo da demonstração; roda a jornada inteira offline.

---

## Como testar (passo a passo do zero)

### 0. Requisitos

- Python **3.11+** (testado em 3.12)
- Node **20.9+** e npm
- Bash e Make

### 1. Clonar e instalar

```sh
git clone https://github.com/arthlz/Hacka-UFPB.git
cd Hacka-UFPB
make install
```

O `make install` cria o `venv` (`.venv`), instala o backend com as dependências de teste (`backend[test]`) e roda `npm ci` no frontend.

### 2. Subir em modo demonstração (offline)

```sh
LLM_PROVIDER=mock make dev
```

- **Site:** <http://localhost:3000> (início) e <http://localhost:3000/planejar>
- **API:** <http://localhost:8000> — health em `/health`, Swagger em `/docs`
- **Entrada:** na página inicial, `Entrar` leva ao login (`/entrar`, com o caminho para criar cadastro). Para avaliar sem conta, use `Entrar sem cadastro` ou abra <http://localhost:3000/planejar?demo=1>.

> Sem internet e sem chave, a jornada inteira funciona. `MOCK_LATENCY_MS` (padrão 700) adiciona uma espera sintética por agente para o progresso SSE ficar visível; `0` responde na hora.

### 3. Testar a jornada de 2 minutos

1. Abra <http://localhost:3000> e clique em **Testar a aula de exemplo** (ou em **Entrar sem cadastro**, que abre `/planejar` na demonstração).
2. Abra uma turma de exemplo — ex.: **Escola Estadual, 8º Ano B** (Infraestrutura Restrita).
3. Em **Contexto da sala**, revise e clique em **Salvar sala**.
4. Em **Alunos**, veja os perfis de demonstração (ou cadastre um aluno fictício com a prova `frontend/public/prova-exemplo.pdf`).
5. Em **Criar plano de aula**, os dados da sala e dos alunos já vêm preenchidos. Informe a disciplina, o assunto e a habilidade da BNCC (ou clique em **Preencher exemplo**) e execute. Ao concluir, **Usar este plano na avaliação** leva o material e o mapa de assentos para a etapa seguinte, sem exportar PDF. Para avaliar um PDF próprio, pule direto para **Avaliação da aula** e use a aula de exemplo.
6. Na **Avaliação da aula**, clique em **Testar aula**.
7. Acompanhe o mapa reagindo e veja os quatro blocos de saída: **Plano de aula**, **Parecer da turma**, **Materiais** (folhas por atividade, com aprovação e cópia do aluno) e **Pós-aula** (relato do professor e sugestões para o PEI).

Um roteiro ensaiado de 4 minutos está em [`docs/roteiro-demo.md`](docs/roteiro-demo.md).

Comandos opcionais:

```sh
make audio   # relato pós-aula por voz: instala o Whisper local e baixa o modelo (~460 MB, exige rede)
make aluno   # portal de prática do aluno em http://127.0.0.1:8010
```

### 4. Variáveis de ambiente

O backend lê `backend/.env` (use `backend/.env.example` como base). As principais:

| Variável | Padrão | Para quê |
| :--- | :--- | :--- |
| `LLM_PROVIDER` | `mock` | Provedor da simulação clássica (`mock` é o único valor no simulador) |
| `LLM_API_KEY` | *(vazio)* | Chave da **OpenRouter** para a orquestração real (`/orquestrar`) |
| `LLM_BASE_URL` | `https://openrouter.ai/api/v1` | Base da API compatível com OpenAI |
| `FAST_MODEL` / `VISION_MODEL` / `JUDGE_MODEL` | `deepseek/deepseek-v4.1-flash-1017` | Modelos de cada papel da orquestração |
| `FALLBACK_MODEL` | `deepseek/deepseek-v4.1-flash` | Modelo de contingência |
| `LLM_BUDGET_USD` | `0.50` | Teto de gasto por execução orquestrada |
| `MOCK_LATENCY_MS` | `0` (700 no `make dev`) | Espera sintética por agente no mock |
| `DATABASE_PATH` | `data/simulador.sqlite` | Caminho do SQLite |
| `FRONTEND_ORIGIN` | `http://localhost:3000` | Origem liberada no CORS |
| `STUDENT_PORTAL_ORIGIN` | `http://127.0.0.1:8010` | Origem do portal de prática do aluno |
| `PRACTICE_TEACHER_KEY` | *(vazio, min. 32 chars)* | Chave docente para emitir links de prática |
| `TRANSCRIBER_MODEL` | `small` | Modelo do Whisper local (relato falado) |
| `RATE_LIMIT_PER_MIN` / `UPLOAD_RATE_LIMIT_PER_MIN` | `60` / `10` | Limites por IP |

O frontend usa `NEXT_PUBLIC_API_URL` para apontar a API (padrão `http://localhost:8000`):

```sh
NEXT_PUBLIC_API_URL=http://127.0.0.1:8001 npm run dev --prefix frontend -- -H 127.0.0.1 -p 3001
```

### 5. Modo real (DeepSeek via OpenRouter) — orquestração

```sh
cp backend/.env.example backend/.env
# edite backend/.env e preencha:  LLM_API_KEY=<sua chave da OpenRouter>
make dev
```

Abra <http://localhost:3000/orquestrar> e siga o formulário: turma, alunos com especificidade, imagens da sala, disciplina/assunto e, opcionalmente, o texto base. A execução é assíncrona (SSE) e gera plano e roteiro de slides.

### 6. Testes automatizados e avaliação

```sh
make test   # pytest (backend + pei-sandbox) + ruff + typecheck (TS) + Vitest (frontend)
make eval   # regera outputs/eval_report.md; sai com erro se algo reprovar
make demo   # jornada completa de API em mock (exige a API no ar)
```

O relatório de avaliação cobre schema, constraints, grounding, cobertura de páginas, *gap recall*, falsos bloqueios, latência, custo e vazamento de canários — além do ciclo pós-plano (folha-base, versão personalizada, aprovação, registro pós-aula e decisão de PEI).

### 7. Publicar (opcional)

```sh
docker compose up --build     # backend :8000 + frontend :3000
bash scripts/deploy.sh        # API no Render (render.yaml) + site na Vercel
```

O site está em <https://isaila.vercel.app/> e é publicado a cada push na `main`: o projeto da Vercel usa `frontend` como Root Directory e lê `NEXT_PUBLIC_API_URL` das variáveis do projeto. Ele usa a API hospedada no Render em modo demonstração; no plano gratuito, os dados gravados ali, inclusive contas, somem a cada reinício.

---

## Estrutura do repositório

```text
backend/app/            API, schemas, privacy_gate, agents (mock), orquestracao (DeepSeek), db, observability
frontend/src/           app (/, /entrar, /cadastro, /planejar, /orquestrar, /ajuda), components, lib
frontend/public/sala/   sprites leves do mapa da sala (gerados por scripts/room_assets.py)
pei-sandbox/            motor agêntico da Fase 1 (terminal, independente do backend)
fixtures/              presets, canários de PII e JSONs fictícios
scripts/               fixtures, demo, eval, geração de tipos, sprites, deploy
specs/                 fonte da verdade do produto (Spec 00–10 + GLOSSARY)
docs/                  roteiro de demo, guia de submissão, portal do aluno
outputs/               eval_report.md
```

O seed traz as turmas `cls_restrita` e `cls_completa`, três alunos globais e a aula de exemplo `les_demo_mat`.

---

## Privacidade e LGPD

- Nenhum texto cru de aluno, prova ou observação vai ao provedor: só `sanitized_text`.
- O nome do aluno fica só no navegador do professor; o servidor e a IA veem o pseudônimo (`[ALUNO_A]`).
- A conta do professor guarda nome, e-mail e função no servidor; a senha fica só como hash (PBKDF2) e a sessão, só como hash do token. Nada do cadastro é enviado a uma IA.
- Canários de `fixtures/pii_canaries.json` são varridos em testes, logs, banco, payload e exportações.
- Revisão humana bloqueia o envio quando há risco residual; material importado exige confirmação explícita.
- No relato pós-aula, áudio e transcrição crua ficam só na memória da requisição; quem é citado pelo nome vira `[PESSOA_n]`.
- A foto da sala não sai do navegador em `/planejar`. Em `/orquestrar` a imagem segue para o modelo de visão sem ser gravada: a tela procura rostos quando o navegador permite, pede a confirmação de que a sala está vazia e a API não aceita o envio sem ela.

---

## Time

- **Cauã Emanuel** — `@cauaemano`
- **Arthur Gabriel** — `@arthlz` · integração, backend e frontend
- **Maria Letícia** — `@mleticiaisabel`
- **Gabriel Belo** — `@gabrielbelo2007`

---

## Limites declarados

- A conta identifica o professor, mas as rotas de turmas, alunos, aulas e simulações ainda não exigem sessão: as turmas são compartilhadas. Sem recuperação de senha, multi-tenant, OCR de manuscrito, editor de slides ou app mobile.
- O mock não mede qualidade semântica real; `helpfulness` exige revisão humana.
- A intenção da aula, os ajustes do encontro e a emissão do link de prática ainda não têm tela: entram pela API.
- Antes de piloto com dados reais: DPA, DPIA, base legal e política de retenção.

Sugestões geradas por IA: a decisão final é sempre do professor.