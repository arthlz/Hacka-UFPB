"""Gamificação e perfil do aluno (Spec 11): adaptação, níveis, conquistas e LGPD."""

import secrets
import sqlite3
from urllib.parse import urlsplit

import pytest
from app.agents.gamification import (
    adapt,
    grant_xp,
    level_state,
    new_profile,
    record_completion,
    settle,
    touch_streak,
)
from app.config import Settings
from app.main import create_app
from app.student_portal import create_portal
from fastapi.testclient import TestClient


def profile(barrier, cognitive="qualquer"):
    return {
        "cognitive_profile": cognitive,
        "gap_map": {
            "error_patterns": [
                {"barrier_type": barrier, "severity": "HIGH", "confidence": 0.9}
            ]
        },
    }


def test_adapt_is_deterministic_and_ignores_diagnosis():
    assert adapt(profile("PREREQUISITE_GAP")).support == "example"
    assert adapt(profile("TEXT_COMPREHENSION")).support == "read"
    assert adapt(profile("WORKING_MEMORY")).support == "steps"
    assert adapt(profile("WORKING_MEMORY")).pace == "short"
    sensory = adapt(profile("SENSORY_OVERLOAD"))
    assert sensory.motion == "reduced"
    assert sensory.feedback_tone == "calm"
    assert sensory.encourage_breaks is True
    assert adapt(profile("ATTENTION_REGULATION")).pace == "short"
    assert adapt(profile("TEXT_COMPREHENSION", "TEA Nível 1")) == adapt(
        profile("TEXT_COMPREHENSION", "Dislexia")
    )
    assert all(a.timer_enabled is False for a in (
        adapt(profile(b)) for b in (
            "PREREQUISITE_GAP", "TEXT_COMPREHENSION", "WORKING_MEMORY",
            "SENSORY_OVERLOAD", "ATTENTION_REGULATION",
        )
    ))


def test_level_curve():
    assert level_state(0) == (1, 0, 40)
    assert level_state(39) == (1, 39, 40)
    assert level_state(40) == (2, 0, 80)
    assert level_state(119) == (2, 79, 80)
    assert level_state(120) == (3, 0, 120)


def test_profile_events_streak_and_badges():
    state = new_profile("stu_x", "now")
    state = grant_xp(state, 10)
    state = touch_streak(state, "2026-11-28")
    state, new = settle(state)
    assert new == ["primeiro-passo"]
    # Conceder de novo não repete a conquista.
    state, again = settle(state)
    assert again == []
    state = touch_streak(state, "2026-11-29")
    state = touch_streak(state, "2026-11-30")
    assert state["streak_days"] == 3 and state["best_streak_days"] == 3
    state, new = settle(state)
    assert "sequencia-3" in new
    # Um dia pulado reinicia a sequência, sem apagar a melhor.
    state = touch_streak(state, "2026-12-02")
    assert state["streak_days"] == 1 and state["best_streak_days"] == 3
    state = record_completion(state, perfect=True)
    state, new = settle(state)
    assert "trilha-completa" in new and "sem-pistas" in new


@pytest.fixture
def practice(tmp_path):
    key = secrets.token_urlsafe(32)
    settings = Settings(
        database_path=tmp_path / "gamification.sqlite", practice_teacher_key=key
    )
    with (
        TestClient(create_app(settings)) as teacher,
        TestClient(create_portal(settings)) as pupil,
    ):
        teacher.headers["Authorization"] = f"Bearer {key}"
        yield teacher, pupil, settings


def assign(teacher, student="stu_tea", **extra):
    response = teacher.post("/api/practice-links", json={"student_id": student, **extra})
    assert response.status_code == 201, response.text
    token = urlsplit(response.json()["url"]).fragment
    return response.json()["id"], {"Authorization": f"Bearer {token}"}


def solve(pupil, auth, item, choice):
    return pupil.post(
        "/practice/answer", headers=auth, json={"item": item, "choice": choice}
    ).json()


def test_pupil_summary_has_no_profile_or_diagnosis(practice):
    teacher, pupil, settings = practice
    link, auth = assign(teacher)
    state = pupil.get("/practice", headers=auth).json()
    assert state["profile"]["level"] == 1 and state["profile"]["xp"] == 0
    assert "adaptation" in state["profile"]
    for forbidden in ("pseudonym", "cognitive_profile", "gap_map", "student_id",
                      "teacher_observations", "evidence", "sensory_triggers"):
        assert forbidden not in state
        assert forbidden not in state["profile"]


def test_answer_grants_xp_once_and_levels(practice):
    teacher, pupil, settings = practice
    link, auth = assign(teacher, "stu_tea")
    first = solve(pupil, auth, 0, 1)
    assert first["correct"] and first["profile"]["xp"] == 10
    assert first["new_badges"][0]["id"] == "primeiro-passo"
    # Reenviar a mesma resposta não duplica XP nem conquista.
    replay = solve(pupil, auth, 0, 1)
    assert replay["correct"] and replay["profile"]["xp"] == 10
    assert replay.get("new_badges") is None


def test_wrong_answer_does_not_grant_xp(practice):
    teacher, pupil, settings = practice
    link, auth = assign(teacher)
    wrong = solve(pupil, auth, 0, 0)
    assert not wrong["correct"] and wrong["profile"]["xp"] == 0


def test_completion_awards_badges_and_streak(practice):
    teacher, pupil, settings = practice
    link, auth = assign(teacher)
    assert solve(pupil, auth, 0, 1)["correct"]
    assert solve(pupil, auth, 1, 0)["correct"]
    done = solve(pupil, auth, 2, 2)
    assert done["progress"]["completed"]
    ids = {badge["id"] for badge in done["profile"]["badges"]}
    assert {"primeiro-passo", "trilha-completa", "sem-pistas"} <= ids
    assert done["profile"]["streak_days"] == 1


def test_teacher_game_endpoint_and_link_context(practice):
    teacher, pupil, settings = practice
    link, auth = assign(teacher, "stu_dislexia", classroom_id="cls_restrita")
    report = teacher.get(f"/api/practice-links/{link}").json()
    assert report["classroom_id"] == "cls_restrita"
    assert report["simulation_id"] is None
    assert report["profile"]["adaptation"]["support"] == "read"
    game = teacher.get("/api/students/stu_dislexia/game").json()
    assert game["pseudonym"] == "[ALUNO_B]"
    assert game["classroom_id"] is None  # preset compartilhado
    assert "cognitive_profile" not in game and "gap_map" not in game
    assert game["summary"]["adaptation"]["support"] == "read"


def test_invalid_link_context_is_rejected(practice):
    teacher, pupil, settings = practice
    response = teacher.post(
        "/api/practice-links", json={"student_id": "stu_tea", "classroom_id": "cls_x"}
    )
    assert response.status_code == 404
    response = teacher.post(
        "/api/practice-links", json={"student_id": "stu_tea", "simulation_id": "sim_x"}
    )
    assert response.status_code == 404


def test_erasure_cascades_to_game_profile(practice):
    teacher, pupil, settings = practice
    link, auth = assign(teacher, "stu_tea")
    solve(pupil, auth, 0, 1)
    with sqlite3.connect(settings.database_path) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("UPDATE students SET deleted_at='removed' WHERE id='stu_tea'")
        assert not db.execute("SELECT * FROM student_gamification").fetchall()
        assert not db.execute("SELECT * FROM practice_links").fetchall()
    assert pupil.get("/practice", headers=auth).status_code == 401