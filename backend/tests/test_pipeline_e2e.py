import asyncio
import json
import runpy
import sqlite3
from threading import Event

import pytest
from app.agents.constraints import validate_output
from app.config import ROOT
from app.db.seed import load_fixture
from app.schemas.classroom import ClassroomContext
from app.schemas.common import ApiError, SimulationEvent
from app.schemas.simulation import JudgeSynthesisOutput
from test_privacy_gate import pdf

PRESET_RUN = {
    "classroom_id": "cls_restrita",
    "lesson_id": "les_demo_mat",
    "student_ids": ["stu_tea", "stu_dislexia", "stu_defasagem"],
}


def consume(client, accepted, **kwargs):
    response = client.get(accepted["events_url"], **kwargs)
    assert response.headers["content-type"].startswith("text/event-stream")
    frames = []
    for block in response.text.strip().split("\n\n") if response.text.strip() else []:
        if block.startswith(":"):
            continue
        event_id, kind, data = block.splitlines()
        event = SimulationEvent.model_validate_json(data.removeprefix("data: "))
        assert (event_id, kind) == (
            "id: " + event.event_id,
            "event: " + event.type.value,
        )
        frames.append(event)
    return frames


def completed(client, accepted):
    frames = consume(client, accepted)
    assert frames[-1].status.value == "COMPLETED", [(e.type, e.message) for e in frames]
    assert [e.progress_pct for e in frames] == sorted(e.progress_pct for e in frames)
    assert [e.status.value for e in frames if e.type.value != "AGENT_COMPLETED"] == [
        "CREATED",
        "ANONYMIZING",
        "SIMULATING_PARALLEL",
        "JUDGING_CONSTRAINTS",
        "COMPLETED",
    ]
    assert (
        consume(client, accepted, headers={"Last-Event-ID": frames[1].event_id})
        == frames[2:]
    )
    assert (
        consume(client, accepted, headers={"Last-Event-ID": frames[-1].event_id}) == []
    )
    body = client.get(accepted["result_url"]).json()
    plan = JudgeSynthesisOutput.model_validate(body["judge_output"])
    assert not validate_output(
        plan,
        ClassroomContext(**body["classroom"]),
        {p["page_index"] for p in body["lesson"]["pages"]},
        {s["pseudonym"] for s in body["students"]},
    )
    return body


def test_full_journey(client, app, tmp_path, caplog, monkeypatch):
    runpy.run_path(str(ROOT / "scripts/make_fixtures.py"))["generate"](tmp_path)
    exam = (tmp_path / "prova_corrigida_com_pii.pdf").read_bytes()
    lesson = (tmp_path / "aula_matematica_6slides.pdf").read_bytes()
    captures, responses = [], []
    provider = app.state.provider.generate

    async def capture(schema, payload, factory):
        captures.append(payload)
        return await provider(schema, payload, factory)

    monkeypatch.setattr(app.state.provider, "generate", capture)

    def post(route, **kwargs):
        response = client.post(route, **kwargs)
        responses.append(response.text)
        return response

    demo = load_fixture("presets.json")["demo_live_input"]
    fields = {
        "classroom_id": "cls_restrita",
        "cognitive_profile": demo["cognitive_profile"],
        "teacher_observations": demo["teacher_observations"],
        "sensory_triggers": json.dumps(demo["sensory_triggers"]),
    }
    response = post("/api/lessons/upload", files={"file": ("aula.pdf", lesson)})
    assert response.status_code == 201
    lesson_id = response.json()["lesson"]["id"]
    files = {"exam_file": ("prova.pdf", exam)}
    assert (
        post("/api/students/preview-privacy", data=fields, files=files).status_code
        == 200
    )
    assert post("/api/students", data=fields, files=files).status_code == 409
    assert captures == []
    headers = {"Idempotency-Key": "criacao"}
    student_resp = post(
        "/api/students",
        data=fields | {"reviewed": "true"},
        files=files,
        headers=headers,
    )
    assert student_resp.status_code == 201
    student = student_resp.json()["student"]
    assert (
        post(
            "/api/students",
            data=fields | {"reviewed": "true"},
            files=files,
            headers=headers,
        ).json()["student"]["id"]
        == student["id"]
    )
    assert student["pseudonym"] == "[ALUNO_D]"
    gap = student["gap_map"]
    assert len(gap["mastered_skills"]) == 2
    assert [p["evidence"][0]["question_id"] for p in gap["error_patterns"]] == [
        "Q3",
        "Q4",
    ]
    form = PRESET_RUN | {
        "lesson_id": lesson_id,
        "student_ids": PRESET_RUN["student_ids"] + [student["id"]],
    }
    assert post("/api/simulations/run", json=form).status_code == 409
    form["reviewed"] = True
    accepted = post("/api/simulations/run", json=form, headers=headers)
    assert accepted.status_code == 202
    accepted = accepted.json()
    body = completed(client, accepted)
    assert (
        post("/api/simulations/run", json=form, headers=headers).json()["simulation_id"]
        == accepted["simulation_id"]
    )
    assert (
        post("/api/simulations/run", json=PRESET_RUN, headers=headers).status_code
        == 409
    )
    assert (
        len(body["judge_output"]["page_by_page_plan"]) == 6
        and body["telemetry"]["total_latency_ms"] > 0
    )
    assert body["telemetry"]["estimated_cost_usd"] == 0
    for mode in ("full", "judge_only"):
        changed = post(
            "/api/simulations/switch-context",
            json={
                "base_simulation_id": accepted["simulation_id"],
                "target_classroom_id": "cls_completa",
                "mode": mode,
            },
        )
        assert changed.status_code == 202
        new = completed(client, changed.json())
        assert (
            new["judge_output"]["context_fingerprint"]
            != body["judge_output"]["context_fingerprint"]
        )
        assert new["judge_output"]["reused_parallel_feedback"] == (mode == "judge_only")
        assert any(
            "projector" in a["required_resources"]
            for p in new["judge_output"]["page_by_page_plan"]
            for a in p["micro_adaptations"]
        )
    assert client.delete("/api/students/" + student["id"]).status_code == 200
    assert student["id"] not in client.get("/api/students").text
    assert post("/api/simulations/run", json=form).status_code == 404
    with sqlite3.connect(app.state.db.path) as db:
        dump = "\n".join(db.iterdump())
    sinks = (
        "\n".join(responses)
        + json.dumps(captures, ensure_ascii=False)
        + dump
        + caplog.text
    )
    for values in load_fixture("pii_canaries.json").values():
        if isinstance(values, list):
            assert all(v.casefold() not in sinks.casefold() for v in values)


def test_cancel_active(client, app, monkeypatch):
    entered = Event()

    async def blocked(*args):
        entered.set()
        await asyncio.Event().wait()

    monkeypatch.setattr(app.state.provider, "generate", blocked)
    job = client.post("/api/simulations/run", json=PRESET_RUN).json()
    assert entered.wait(5)
    assert client.post(job["result_url"] + "/cancel").json()["status"] == "CANCELLED"
    assert consume(client, job)[-1].status.value == "CANCELLED"
    assert client.get(job["result_url"]).json()["judge_output"] is None


def test_partial_and_total_failure(client, app, monkeypatch):
    original = app.state.provider.generate

    async def fail_one(schema, payload, factory):
        if payload.get("student", {}).get("id") == "stu_tea":
            raise RuntimeError()
        return await original(schema, payload, factory)

    monkeypatch.setattr(app.state.provider, "generate", fail_one)
    body = completed(
        client, client.post("/api/simulations/run", json=PRESET_RUN).json()
    )
    assert body["failed_agents"] == ["student:stu_tea"]

    async def fail_all(*args):
        raise RuntimeError()

    monkeypatch.setattr(app.state.provider, "generate", fail_all)
    job = client.post("/api/simulations/run", json=PRESET_RUN).json()
    assert consume(client, job)[-1].status.value == "FAILED"


@pytest.mark.parametrize(
    "data,status",
    [(b"MZ123", 415), (pdf(*(["aula"] * 26)), 422), (b"a" * (16 * 1024 * 1024), 413)],
)
def test_bad_upload(client, data, status):
    res = client.post("/api/lessons/upload", files={"file": ("aula.pdf", data)})
    assert res.status_code == status
    assert ApiError(**res.json()).request_id == res.headers["x-request-id"]


def test_health_unavailable(client, app, monkeypatch):
    def fail():
        raise RuntimeError()

    monkeypatch.setattr(app.state.db, "connection", fail)
    assert client.get("/health").status_code == 503


def test_history_export_and_delete(client):
    body = completed(client, client.post("/api/simulations/run", json=PRESET_RUN).json())
    sid = body["id"]
    listing = client.get("/api/simulations", params={"classroom_id": "cls_restrita"})
    assert listing.status_code == 200
    assert listing.json()["total"] == 1
    assert listing.json()["items"][0]["id"] == sid

    markdown = client.get(f"/api/simulations/{sid}/export.md")
    assert markdown.status_code == 200
    assert markdown.headers["content-type"].startswith("text/markdown")
    for heading in ("Plano consolidado", "Página a página", "PEI vivo", "Telemetria"):
        assert heading in markdown.text
    assert body["judge_output"]["disclaimer"] in markdown.text

    exported = client.get(f"/api/simulations/{sid}/export.json")
    assert exported.status_code == 200
    assert exported.json() == body

    for values in load_fixture("pii_canaries.json").values():
        if isinstance(values, list):
            assert all(v not in markdown.text for v in values)

    assert client.delete(f"/api/simulations/{sid}").status_code == 200
    assert client.get(f"/api/simulations/{sid}").status_code == 404
    assert client.get("/api/simulations").json()["total"] == 0


def test_lesson_soft_delete(client):
    response = client.post(
        "/api/lessons/upload", files={"file": ("aula.pdf", pdf("Aula\nResolva 1)"))}
    )
    assert response.status_code == 201
    lesson_id = response.json()["lesson"]["id"]
    assert client.delete(f"/api/lessons/{lesson_id}").status_code == 200
    assert lesson_id not in client.get("/api/lessons").text
    job = client.post(
        "/api/simulations/run",
        json=PRESET_RUN | {"lesson_id": lesson_id},
    )
    assert job.status_code == 404


def test_failed_event_carries_code_and_retryable(client, app, monkeypatch):
    async def fail_all(*args):
        raise RuntimeError("detalhe interno que não pode chegar ao cliente")

    monkeypatch.setattr(app.state.provider, "generate", fail_all)
    job = client.post("/api/simulations/run", json=PRESET_RUN).json()
    last = consume(client, job)[-1]
    assert (last.type.value, last.status.value, last.progress_pct) == ("FAILED", "FAILED", 100)
    assert last.payload == {"code": "LLM_UNAVAILABLE", "retryable": True}
    body = client.get(job["result_url"]).json()
    assert body["error"] == {
        "code": "LLM_UNAVAILABLE",
        "message": last.message,
        "retryable": True,
    }
    assert "detalhe interno" not in json.dumps(body, ensure_ascii=False) + last.message


def test_global_timeout_ends_cancelled_with_friendly_message(client, app, monkeypatch):
    from app.agents import orchestrator

    real_timeout = asyncio.timeout

    async def never(*args):
        await asyncio.Event().wait()

    monkeypatch.setattr(app.state.provider, "generate", never)
    monkeypatch.setattr(orchestrator.asyncio, "timeout", lambda _: real_timeout(0.05))
    job = client.post("/api/simulations/run", json=PRESET_RUN).json()
    last = consume(client, job)[-1]
    # Spec 00: timeout global vai para CANCELLED, com STATUS_CHANGED em 100%.
    assert (last.type.value, last.status.value, last.progress_pct) == (
        "STATUS_CHANGED",
        "CANCELLED",
        100,
    )
    assert last.payload == {"code": "LLM_TIMEOUT", "retryable": True}
    assert "tempo limite" in last.message
    assert client.get(job["result_url"]).json()["judge_output"] is None
