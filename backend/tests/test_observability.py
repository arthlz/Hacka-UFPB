import json
import logging

from app.config import Settings
from app.main import create_app
from app.observability.logging import JsonFormatter
from fastapi.testclient import TestClient


def test_json_log_redacts_sensitive_fields():
    record = logging.LogRecord(
        "simulador", logging.INFO, __file__, 1, "simulation.status_changed", (), None
    )
    record.fields = {
        "request_id": "req_1",
        "simulation_id": "sim_1",
        "teacher_observations": "Mariana Costa Lima, CPF 442.118.900-02",
        "filename": "prova_joao_silva.pdf",
        "status": "COMPLETED",
    }
    payload = json.loads(JsonFormatter().format(record))
    assert payload["simulation_id"] == "sim_1"
    assert payload["status"] == "COMPLETED"
    assert payload["teacher_observations"] == "[REDACTED]"
    assert payload["filename"] == "[REDACTED]"
    assert "Mariana Costa Lima" not in json.dumps(payload)
    assert "prova_joao_silva.pdf" not in json.dumps(payload)


def test_rate_limit_envelope(tmp_path):
    app = create_app(
        Settings(database_path=tmp_path / "rate.sqlite", rate_limit_per_min=2)
    )
    with TestClient(app) as client:
        assert client.get("/health").status_code == 200
        assert client.get("/health").status_code == 200
        blocked = client.get("/health")
    assert blocked.status_code == 429
    body = blocked.json()
    assert body["code"] == "RATE_LIMITED"
    assert body["request_id"] == blocked.headers["x-request-id"]
    assert body["schema_version"] == "1.0"


def test_upload_rate_limit(tmp_path):
    app = create_app(
        Settings(
            database_path=tmp_path / "upload.sqlite",
            rate_limit_per_min=100,
            upload_rate_limit_per_min=1,
        )
    )
    with TestClient(app) as client:
        first = client.post(
            "/api/lessons/upload", files={"file": ("aula.pdf", b"MZ")}
        )
        blocked = client.post(
            "/api/lessons/upload", files={"file": ("aula.pdf", b"MZ")}
        )
    assert first.status_code == 415
    assert blocked.status_code == 429
    assert blocked.json()["code"] == "RATE_LIMITED"


def test_metrics_snapshot(tmp_path):
    app = create_app(Settings(database_path=tmp_path / "metrics.sqlite"))
    with TestClient(app) as client:
        preview = client.post(
            "/api/students/preview-privacy",
            data={
                "teacher_observations": "Aluno: Pessoa Exemplo, CPF 529.982.247-25"
            },
        )
        assert preview.status_code == 200
        metrics = client.get("/metrics")
    assert metrics.status_code == 200
    snapshot = metrics.json()
    assert snapshot["schema_version"] == "1.0"
    keys = " ".join(snapshot["histograms"])
    assert "privacy_gate_latency_ms" in keys
    counters = snapshot["counters"]
    assert counters["privacy_human_review_total"] >= 1
    assert any(
        key.startswith("privacy_entities_removed_total")
        for key in counters
    )
