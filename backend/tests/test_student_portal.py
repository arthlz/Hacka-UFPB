import secrets
import sqlite3
from urllib.parse import urlsplit

import pytest
from app.config import Settings
from app.main import create_app
from app.student_portal import create_portal
from fastapi.testclient import TestClient


@pytest.fixture
def practice(tmp_path):
    key = secrets.token_urlsafe(32)
    settings = Settings(
        database_path=tmp_path / "portal.sqlite", practice_teacher_key=key
    )
    with (
        TestClient(create_app(settings)) as teacher,
        TestClient(create_portal(settings)) as pupil,
    ):
        teacher.headers["Authorization"] = f"Bearer {key}"
        yield teacher, pupil, settings


def assign(teacher, student="stu_tea"):
    response = teacher.post("/api/practice-links", json={"student_id": student})
    assert (
        response.status_code == 201 and response.headers["cache-control"] == "no-store"
    )
    token = urlsplit(response.json()["url"]).fragment
    return response.json()["id"], {"Authorization": f"Bearer {token}"}


def test_progress_and_tutor(practice):
    teacher, pupil, settings = practice
    link, auth = assign(teacher)
    _, other = assign(teacher, "stu_defasagem")
    assert pupil.get("/aluno").status_code == 200
    assert pupil.get("/api/students", headers=auth).status_code == 404
    assert pupil.get("/practice").status_code == 401
    assert teacher.get(f"/api/practice-links/{link}", headers=auth).status_code == 403

    def answer(item, choice):
        return pupil.post(
            "/practice/answer", headers=auth, json={"item": item, "choice": choice}
        )

    payloads = []
    original = pupil.app.state.provider.generate

    async def spy(schema, payload, factory):
        payloads.append(payload)
        return await original(schema, payload, factory)

    pupil.app.state.provider.generate = spy
    first = pupil.post("/practice/hint", headers=auth).json()["hint"]
    assert pupil.post("/practice/hint", headers=other).json()["hint"] != first
    assert answer(1, 0).status_code == 409
    assert answer(0, 3).status_code == 422
    for _ in range(2):
        wrong = answer(0, 0).json()
        assert not wrong["correct"] and wrong["progress"]["errors"] == 1
    assert pupil.post("/practice/hint", headers=auth).json()["hint"] != first
    assert payloads == [
        {"item": 0, "errors": 0, "support": "steps"},
        {"item": 0, "errors": 0, "support": "example"},
        {"item": 0, "errors": 1, "support": "steps"},
    ]
    for _ in range(2):
        assert answer(0, 1).json()["progress"]["xp"] == 10
    assert answer(1, 0).json()["correct"]
    assert answer(2, 2).json()["progress"]["completed"]
    assert pupil.post("/practice/hint", headers=auth).status_code == 409
    assert pupil.get("/practice", headers=other).json()["errors"] == 0
    with TestClient(create_portal(settings)) as reopened:
        result = reopened.get("/practice", headers=auth).json()
        report = teacher.get(f"/api/practice-links/{link}").json()
        assert report.pop("items")[0] == {"item": 0, "correct": 1, "errors": 1}
        assert report.pop("classroom_id") is None
        assert report.pop("simulation_id") is None
        assert result == report
        assert result["xp"] == 30 and result["question"] is None
    assert teacher.delete(f"/api/practice-links/{link}").status_code == 204
    assert pupil.get("/practice", headers=auth).status_code == 401
    with sqlite3.connect(settings.database_path) as db:
        assert not db.execute("SELECT * FROM practice_attempts").fetchall()


def test_expiry_and_erasure(practice):
    teacher, pupil, settings = practice
    link, auth = assign(teacher)
    with sqlite3.connect(settings.database_path) as db:
        assert auth["Authorization"].split()[1] not in "\n".join(db.iterdump())
        db.execute("UPDATE practice_links SET expires=0 WHERE id=?", (link,))
    assert pupil.get("/practice", headers=auth).status_code == 401
    assert teacher.get(f"/api/practice-links/{link}").status_code == 404
    live, auth = assign(teacher)
    pupil.post(
        "/practice/answer", headers=auth, json={"item": 0, "choice": 1}
    ).raise_for_status()
    with sqlite3.connect(settings.database_path) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("UPDATE students SET deleted_at='removed' WHERE id='stu_tea'")
        assert not db.execute("SELECT * FROM practice_links").fetchall()
        assert not db.execute("SELECT * FROM practice_attempts").fetchall()
    assert pupil.get("/practice", headers=auth).status_code == 401
    assert teacher.get(f"/api/practice-links/{live}").status_code == 404
