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
