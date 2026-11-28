SHELL := /bin/bash
PY := .venv/bin/python
export NEXT_TELEMETRY_DISABLED := 1

.PHONY: install dev test fixtures
install:
	python3 -m venv .venv
	$(PY) -m pip install -e './backend[test]'
	npm ci --prefix frontend

# No mock, uma espera sintética por agente deixa o progresso SSE visível na demo.
dev: export MOCK_LATENCY_MS ?= 700
dev:
	@rm -rf frontend/.next
	@set -e; $(PY) -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --no-access-log & api=$$!; \
	npm run dev --prefix frontend -- -H 127.0.0.1 -p 3000 & web=$$!; \
	trap 'kill $$api $$web 2>/dev/null || true; wait' EXIT; trap 'exit 0' INT TERM; wait -n $$api $$web

test:
	$(PY) -m pytest -q backend/tests
	cd pei-sandbox && ../$(PY) -m pytest -q tests
	$(PY) -m ruff check backend scripts pei-sandbox
	npm run typecheck --prefix frontend
	npm test --prefix frontend

fixtures:
	$(PY) scripts/make_fixtures.py

# Relato pós-aula falado: instala o Whisper local e baixa o modelo uma vez (exige rede).
.PHONY: audio
audio:
	$(PY) -m pip install -e './backend[audio]'
	PYTHONPATH=backend $(PY) -c "from app.config import Settings; from app.privacy_gate.audio import WhisperTranscriber; WhisperTranscriber(Settings().transcriber_model).load()"

.PHONY: aluno
aluno:
	$(PY) -m uvicorn app.student_portal:app --app-dir backend --host 127.0.0.1 --port 8010 --no-access-log

.PHONY: demo
demo:
	$(PY) scripts/demo.py

.PHONY: eval
eval:
	$(PY) scripts/eval.py
