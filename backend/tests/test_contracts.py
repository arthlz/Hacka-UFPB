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
