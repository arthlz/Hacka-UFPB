# AGENTS.md

Guia curto para quem altera este repositório. Produto e contratos: `specs/` (a Spec 00 vence em caso de conflito). Decisões: `DECISIONS.md`.

## Verificar

```sh
.venv/bin/python -m pytest -q backend/tests   # ~12 s, sem rede
.venv/bin/ruff check backend scripts
npm run typecheck --prefix frontend
make demo                                     # exige a API no ar; API_URL muda o alvo
make eval                                     # regrava outputs/eval_report.md
```

`make dev` sobe API (8000) e Next (3000) sem reload do backend: reinicie após mudar Python. Para testar em paralelo a outro servidor, use outra porta e outro banco: `DATABASE_PATH=/tmp/x.sqlite MOCK_LATENCY_MS=700 .venv/bin/python -m uvicorn app.main:app --app-dir backend --port 8011`.

## Invariantes

- Contratos em `backend/app/schemas/` são congelados. Mudou um schema, rode `scripts/domain_types.py` para regerar `frontend/src/types/domain.ts`; `test_types_match` cobra a igualdade.
- Todo texto de professor passa por `privacy_gate.anonymizer.scrub` antes de chegar a `provider.generate`. A aula usa `SessionAliasRegistry(scope="lesson")`.
- Texto do documento só entra em `original_excerpt`. Os demais campos do plano são validados por `agents/constraints.py` e não podem citar o material.
- Cada sinal de `CATALOG` em `agents/mock_agents.py` termina com uma ideia que não usa recurso nem palavra vetada. `test_mock_judge_respects_every_classroom` varre as 64 combinações de recursos.
- Nome novo de pessoa em teste precisa ser fictício. Os canários de `fixtures/pii_canaries.json` derrubam qualquer resposta, log ou linha de banco que os contenha.
- Testes forçam `MOCK_LATENCY_MS=0` em `conftest.py`. Passe `Settings(mock_latency_ms=...)` quando o teste medir tempo.
- Texto visível ao professor não mostra enum, código de regra, id nem token cru: o rótulo vem de `frontend/src/lib/labels.ts` (`studentName`, `RULE_LABELS`, `PRIORITY_LABELS`). Dado técnico vai para `components/simulation/Bastidores.tsx`.
- Componentes usam só as cores semânticas de `frontend/tailwind.config.ts` (`paper`, `sheet`, `ink`, `line`, `board`, `pen`, `mark`, `hi`). Nada de `slate-*`, `indigo-*` ou hex em `className`.
- `frontend/src/lib/sample.ts` é um recorte do resultado do mock para `les_demo_mat`. Mudou `CATALOG` em `agents/mock_agents.py`, regere o recorte para a página inicial não divergir do produto.

## Frontend

Telas: `/` (início), `/cadastro` (cadastro local, só `localStorage`), `/planejar` (planejamento), `/orquestrar` (orquestração agêntica). Mudou `tailwind.config.ts` ou instalou pacote, reinicie o `next dev`: o servidor em execução guarda a configuração antiga e responde 500 com "class does not exist".

## Orquestração agêntica no produto (`backend/app/orquestracao/`)

Caminho que o `/orquestrar` usa. Tudo roda em DeepSeek V4.1 Flash (visão, estruturação, planejador, agentes, Juiz, gerador de slides); não há rota para outro provedor.

```sh
.venv/bin/python -m pytest -q backend/tests/test_orquestracao_api.py
DATABASE_PATH=/tmp/orq.sqlite .venv/bin/python -m uvicorn app.main:app --app-dir backend --port 8099
curl -s localhost:8099/api/orquestracao/status   # confirma modelo e chave ativa
```

O professor fornece, nesta ordem: turma (série, total de alunos, duração, mediador, recursos, ruído), descrição e dinâmica da turma, cada aluno com especificidade (descrição livre + posição atual), imagens da sala, confirmação/correção das cadeiras e da grade detectadas, disciplina e assunto e, opcionalmente, o capítulo/texto base. Nada disso é inferido pelo modelo.

- Rotas em `backend/app/api/orquestracao.py` (prefixo `/api/orquestracao`): `status`, `salas/analisar-imagens`, `conteudos-base/extrair`, `turmas` (POST/GET), `turmas/{id}`, `turmas/{id}/sala` (PUT confirma a sala), `turmas/{id}/aulas` (POST 202), `aulas` (GET), `aulas/{id}`, `aulas/{id}/eventos` (SSE), `aulas/{id}/plano.md`, `aulas/{id}/roteiro-slides.md`. O cliente tipado é `frontend/src/lib/orquestracaoApi.ts`; mudou rota ou campo, mude os dois.
- A visão de sala (`etapas.analisar_sala`) devolve cadeiras, grade, estruturas e marcadores; a contagem só vale depois que o professor confirma em `PUT turmas/{id}/sala`. Sem imagem, a sala vem de `origem_layout="manual"`.
- Geometria, atrito, posições candidatas e validação de movimento são código (`classroom.py`, `validacao.py`), nunca saída de modelo. O Juiz propõe; movimento inválido é descartado e o otimizador só entra se reduzir o atrito.
- Texto do professor passa pelo `privacy_gate` antes do provedor; alunos viram `ALUNO_NN` e `llm.py` recusa enviar se um nome protegido escapar. Diagnóstico e nome real não saem em SSE, export nem resposta.
- Falha de um agente-aluno não derruba a aula: ele entra em `nao_avaliados`, fica fora das réplicas e das micro-adaptações, e o Juiz é informado.
- Export Markdown usa rótulo legível (`exportador.ROTULOS_RECURSO`), não o enum: `livro_didatico` vira "Livro didático por aluno".
- BNCC sem consulta: `GET /bncc/sugestoes?disciplina=&serie=&assunto=` ranqueia o catálogo local (`orquestracao/bncc.py`, determinístico, sem modelo) e devolve `para_o_professor` em português, o objeto de conhecimento e o motivo. O professor confirma até 3; `NovaAulaInput.habilidades_escolhidas` faz `resolver_bncc_aula` pular a chamada ao modelo e o plano fechar exatamente nesses códigos. Código fora do catálogo é 422. A tela e o Markdown mostram `habilidades_detalhe`, nunca só o código.
- Rótulo de interface fala em conversa, não em mecanismo: a profundidade do diálogo aparece como "Quanto os agentes conversam entre si" (completa/curta). Termos como "rodadas", "pareceres paralelos" e "réplica no mural" ficam no backend.
- Plano final segue "Planejamento de Aula Para Neurodivergentes" (`Docs/HackAI`): `PlanoAula` carrega `objetivo` sem método, `pre_avaliacao_compactacao`, `barreiras_previstas`, `camada_1_dua`, `camada_2`, `camada_3`, `avaliacao_formativa` e `monitoramento`. `inclusao.py` recusa por código a Camada 1 vazia, avaliação sem dois formatos equivalentes e os erros do documento (efeito velcro, currículo paralelo, retirada da aula nuclear, agrupamento homogêneo, "um ensina, um apoia" como padrão, repetição para quem termina rápido, aluno isolado no fundo). O erro volta ao Juiz como feedback de retentativa.
- A turma não é só neurodivergente: a Camada 1 vale para todos e a Camada 3 existe apenas para os alunos que o professor descreveu. O Agente Turma defende a maioria sem especificidade; nenhuma micro-adaptação é criada para id não avaliado.
- Entradas do professor: disciplina, assunto, `roteiro_basico` (opcional) e capítulo/texto base (opcional). Obrigatórios: sala (imagem + número de alunos confirmado), descrição da turma e descrição de cada aluno com especificidade.
- Entrega: `GET /aulas/{id}/plano.pdf` (PDF do plano inclusivo), `GET /aulas/{id}/roteiro-slides.md` (conteúdo por slide, renderizado fora do produto), `POST /aulas/{id}/validar` (professor aceita) e `POST /aulas/{id}/revisoes` com `{ajustes, rodadas}` (nova versão herda `aula_base_id`, recebe o plano anterior e o pedido no prompt do Juiz). O `conteudo_base_texto` fica sanitizado na aula para a revisão não perder o capítulo.


## Motor agêntico (`pei-sandbox/`)

Fase 1 do Plano de Implementação: Orquestrador-Juiz, agentes-aluno e Agente Turma, rodando pelo terminal e sem tocar no backend. O professor informa disciplina, assunto, imagens da sala, os alunos com especificidade (descrição livre) e a turma; Estruturador, Visão e Planejador preparam o resto. Os agentes conversam em duas rodadas (pareceres em paralelo, depois réplica pelo mural do Orquestrador) e o Juiz decide plano, vetos, micro-adaptações e assentos.

```sh
cd pei-sandbox
uv venv --python 3.12 .venv && uv pip install --python .venv/bin/python -e '.[test]'
cp .env.example .env                          # preencher LLM_API_KEY (OpenRouter)
.venv/bin/python -m pytest -q tests           # ~2 s, sem rede (transporte falso em test_orquestracao.py)
.venv/bin/ruff check motor scripts tests
.venv/bin/python scripts/smoke_test.py        # rodada real com as 3 personas (~90 s, ~US$ 0,02)
.venv/bin/python scripts/smoke_test.py --falhar r1:ALUNO_02   # um agente cai; o lote segue
```

- Modelos no `.env`: `FAST_MODEL`/`VISION_MODEL`/`JUDGE_MODEL` = `deepseek/deepseek-v4.1-flash-1017` (DeepSeek em todos os contextos; o Juiz usa raciocínio `medium`). `LLM_BUDGET_USD` limita o gasto por execução.
- Estruturador, Visão e Planejador ficam em cache em `out/cache/` (o mesmo rascunho entre execuções); `--sem-cache` refaz. Execuções completas vão para `out/runs/<id>.json` (fora do git).
- Nome real só existe em `data/casos/*/entrada.json`. O pipeline troca por `ALUNO_NN` antes de qualquer chamada e `LLM.gerar` recusa enviar texto que ainda contenha um nome protegido.
- Toda saída de modelo passa por Pydantic e por validações de domínio; o erro volta ao modelo em até 2 retentativas (3 no Juiz). Regras rígidas (recurso ausente, atendimento individual longo sem mediador, tempo, micro-adaptação por aluno avaliado, cobertura das lacunas, conflitos da réplica) ficam em `motor/validacao.py` e `motor/judge.py`.
- Assento é decidido sobre a grade por código (`motor/classroom.py`, fórmula do protótipo da sala viva). O Juiz propõe; movimento inválido é descartado um a um; o otimizador só entra se a proposta não reduzir o atrito.
- `data/casos/<caso>/verificacao.json` guarda os critérios por persona (de `Personas.md`). Só o harness lê esse arquivo; os agentes nunca o recebem.
- `data/bncc/matematica.json` é o catálogo de códigos aceitos pelo Estruturador (Álgebra, 6º ao 9º ano). Assunto fora dele sai sem código, em vez de código inventado.
