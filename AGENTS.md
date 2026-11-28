# AGENTS.md

Guia curto para quem altera este repositório. Produto e contratos: `specs/` (a Spec 00 vence em caso de conflito). Decisões: `DECISIONS.md`.

## Verificar

```sh
.venv/bin/python -m pytest -q backend/tests   # ~20 s, sem rede
.venv/bin/ruff check backend scripts          # regras fixadas em ruff.toml
npm run typecheck --prefix frontend
npm test --prefix frontend                    # Vitest, só a lógica de src/lib
make demo                                     # exige a API no ar; API_URL muda o alvo
make eval                                     # regrava outputs/eval_report.md; sai com erro se algo reprovar
python3 scripts/room_assets.py                # regera frontend/public/sala; exige Pillow e os originais de imagens/
```

`make test` roda os quatro primeiros. O GitHub Actions (`.github/workflows/ci.yml`) roda os mesmos passos, o build do frontend e `scripts/eval.py` em push para `main` e `develop` e em pull request.

`make dev` sobe API (8000) e Next (3000) sem reload do backend: reinicie após mudar Python. Um segundo `next dev` na mesma pasta disputa o `.next`: para testar em paralelo, copie `frontend/src` e os arquivos de configuração para outra pasta (link simbólico de `src` dá 404) e ligue `node_modules` e `public` por link. Para testar em paralelo a outro servidor, use outra porta e outro banco: `DATABASE_PATH=/tmp/x.sqlite MOCK_LATENCY_MS=700 .venv/bin/python -m uvicorn app.main:app --app-dir backend --port 8011`.

## Invariantes

- Contratos em `backend/app/schemas/` são congelados. Mudou um schema, rode `scripts/domain_types.py` para regerar `frontend/src/types/domain.ts`; `test_types_match` cobra a igualdade.
- Todo texto de professor passa por `privacy_gate.anonymizer.scrub` antes de chegar a `provider.generate`. A aula usa `SessionAliasRegistry(scope="lesson")`.
- Texto do documento só entra em `original_excerpt`. Os demais campos do plano são validados por `agents/constraints.py` e não podem citar o material.
- Cada sinal de `CATALOG` em `agents/mock_agents.py` termina com uma ideia que não usa recurso nem palavra vetada. `test_mock_judge_respects_every_classroom` varre as 64 combinações de recursos.
- Nome novo de pessoa em teste precisa ser fictício. Os canários de `fixtures/pii_canaries.json` derrubam qualquer resposta, log ou linha de banco que os contenha.
- Testes forçam `MOCK_LATENCY_MS=0` em `conftest.py`. Passe `Settings(mock_latency_ms=...)` quando o teste medir tempo.
- Relato pós-aula falado: o áudio e a transcrição crua ficam só na memória da requisição; o texto passa por `scrub` antes de ser devolvido, gravado ou enviado a `provider.generate`. `make audio` instala o Whisper local (extra `audio`) e baixa o modelo; sem ele a API responde `503 TRANSCRIBER_UNAVAILABLE` e o texto continua funcionando. Testes trocam `app.state.transcriber` por um falso: nenhum teste carrega modelo.
- `scrub` não altera os tokens que ele mesmo emite. Texto já pseudonimizado pode ser reenviado (prévia, correção do professor, edição de rascunho).
- Texto visível ao professor não mostra enum, código de regra, id nem token cru: o rótulo vem de `frontend/src/lib/labels.ts` (`studentName`, `RULE_LABELS`, `PRIORITY_LABELS`). Dado técnico vai para `components/simulation/Bastidores.tsx`.
- Componentes usam só as cores semânticas de `frontend/tailwind.config.ts` (`paper`, `sheet`, `ink`, `line`, `board`, `pen`, `mark`, `hi`; `room` só no mapa da sala). Nada de `slate-*`, `indigo-*` ou hex em `className`.
- `frontend/src/lib/sample.ts` é um recorte do resultado do mock para `les_demo_mat`. Mudou `CATALOG` em `agents/mock_agents.py`, regere o recorte para a página inicial não divergir do produto.
- O nome do aluno nunca chega ao banco: `student_name` só registra o pseudônimo no scrub. Na tela, o nome vem de `lib/studentNames.ts` (`localStorage`).
- O mapa da sala vive em `RoomMap.canvas` (formato em `frontend/src/lib/room.ts`). `seat_grid` em `agents/room_reader.py` e `seatGrid` em `room.ts` fazem a mesma conta: mude os dois e regere `fixtures/seat_grid.json` (comando em `fixtures/README.md`), que os testes dos dois lados conferem.
- A foto da sala não é enviada: só a grade de `PhotoSignals`. Não crie endpoint que receba a imagem.

## Frontend

Telas: `/` (início), `/cadastro` (cadastro local, só `localStorage`), `/planejar` (área de trabalho por turma: sala, alunos, simular). Teste de função pura fica em `frontend/src/lib/__tests__/*.test.ts`; componente não tem teste, só typecheck e build. Mudou `tailwind.config.ts` ou instalou pacote, reinicie o `next dev`: o servidor em execução guarda a configuração antiga e responde 500 com "class does not exist".
