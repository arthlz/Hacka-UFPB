# AGENTS.md

Guia curto para quem altera este repositório. Produto e contratos: `specs/` (a Spec 00 vence em caso de conflito). Decisões: `DECISIONS.md`.

## Verificar

```sh
.venv/bin/python -m pytest -q backend/tests   # ~12 s, sem rede
.venv/bin/ruff check backend scripts
npm run typecheck --prefix frontend
make demo                                     # exige a API no ar; API_URL muda o alvo
make eval                                     # regrava outputs/eval_report.md
python3 scripts/room_assets.py                # regera frontend/public/sala; exige Pillow e os originais de imagens/
```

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
- Conta do professor: senha só como PBKDF2 em `users`; `auth_sessions` guarda o SHA-256 do token, nunca o token. O navegador guarda token (`simulador.sessao.v1`) e cópia do perfil (`simulador.cadastro.v1`); um `401` limpa os dois. `/planejar` abre sem conta só pela demonstração (`simulador.demo.v1` ou `?classroom`/`?bastidores=1`/`?demo=1`).
- O mapa da sala vive em `RoomMap.canvas` (formato em `frontend/src/lib/room.ts`). `seat_grid` em `agents/room_reader.py` e `seatGrid` em `room.ts` fazem a mesma conta: mude os dois.
- A foto da sala não é enviada: só a grade de `PhotoSignals`. Não crie endpoint que receba a imagem.

## Frontend

Telas: `/` (início), `/entrar` (login e criação de conta), `/cadastro` (criar conta sem sessão ou editar o perfil logado), `/planejar` (área de trabalho por turma: sala, alunos, simular). Mudou `tailwind.config.ts` ou instalou pacote, reinicie o `next dev`: o servidor em execução guarda a configuração antiga e responde 500 com "class does not exist".
- O produto se chama **Isaila** na interface. A página inicial monta a sala com `components/room/RoomScene.tsx` e os sprites de `frontend/public/sala/`; `imagens/` guarda os originais e não entra no build.
