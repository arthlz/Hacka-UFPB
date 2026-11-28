import asyncio
import runpy

import pytest
from app.config import ROOT
from app.db.seed import load_fixture, preset_models, seed
from app.schemas.classroom import ClassroomContext
from app.schemas.simulation import ClassAgentFeedback
from pydantic import ValidationError


def test_presets(client, app):
    asyncio.run(seed(app.state.db))
    for table, models in preset_models().items():
        data = client.get(f"/api/{table}").json()
        assert data["total"] == len(models)
        for item, m in zip(data["items"], models):
            assert type(m).model_validate(item).schema_version == "1.0"
    assert client.get("/health").json()["checks"]["llm_provider"] == "mock"


def test_cors_loopback(client):
    # O preview do editor serve a mesma página em outra porta de loopback.
    for origin in (
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://127.0.0.1:40667",
    ):
        response = client.get("/health", headers={"Origin": origin})
        assert response.headers["access-control-allow-origin"] == origin


def test_cors_rejects_other_origins(client):
    response = client.get("/health", headers={"Origin": "https://evil.example"})
    assert "access-control-allow-origin" not in response.headers


def test_fingerprint():
    room = load_fixture("presets.json")["classrooms"][0]
    base = ClassroomContext(**room).constraint_fingerprint()
    assert (
        ClassroomContext(
            **(
                room
                | {
                    "name": "Sala",
                    "available_resources": room["available_resources"][::-1],
                }
            )
        ).constraint_fingerprint()
        == base
    )
    assert (
        ClassroomContext(**(room | {"duration_minutes": 30})).constraint_fingerprint()
        != base
    )
    with pytest.raises(ValidationError):
        ClassroomContext(**room, unknown=True)


def test_types_match():
    render = runpy.run_path(str(ROOT / "scripts/domain_types.py"))["render"]
    assert (ROOT / "frontend/src/types/domain.ts").read_text() == render()


def test_provider(app):
    payload = dict(
        bncc_alignment_notes="Revisar objetivo.",
        estimated_pace_minutes=42,
        collective_bottlenecks=[],
        latency_ms=0,
    )
    result = asyncio.run(
        app.state.provider.generate(
            ClassAgentFeedback, payload, ClassAgentFeedback.model_validate
        )
    )
    assert result.latency_ms >= 0


def test_classroom_create_update(client):
    raw = load_fixture("presets.json")["classrooms"][0]
    form = {key: value for key, value in raw.items() if key != "id"}
    created = client.post("/api/classrooms", json=form)
    assert created.status_code == 201
    data = created.json()
    classroom = data["classroom"]
    assert classroom["id"].startswith("cls_")
    assert data["constraint_fingerprint"] == ClassroomContext(
        **classroom
    ).constraint_fingerprint()
    assert "NO_INTERNET_APPS" in data["active_rules"]
    assert "NO_PROJECTOR_VISUAL" in data["active_rules"]
    assert client.get("/api/classrooms").json()["total"] >= 3

    renamed = client.put(
        f"/api/classrooms/{classroom['id']}",
        json={"name": "Outra sala", "notes": "Sem efeito no hash"},
    )
    assert renamed.status_code == 200
    assert renamed.json()["constraint_fingerprint"] == data["constraint_fingerprint"]

    changed = client.put(
        f"/api/classrooms/{classroom['id']}",
        json={"available_resources": ["whiteboard", "projector", "internet"]},
    )
    assert changed.status_code == 200
    assert changed.json()["constraint_fingerprint"] != data["constraint_fingerprint"]
    assert "NO_INTERNET_APPS" not in changed.json()["active_rules"]
    assert "NO_PROJECTOR_VISUAL" not in changed.json()["active_rules"]

    fetched = client.get(f"/api/classrooms/{classroom['id']}").json()
    assert fetched["classroom"]["name"] == "Outra sala"
    assert fetched["active_rules"] == changed.json()["active_rules"]
