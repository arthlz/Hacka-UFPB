"""Workspace por turma: leitura de fotos da sala, texto da turma e perfil escrito pelo professor."""

import json
import sqlite3

from app.agents.room_reader import seat_grid
from app.schemas.room import GRID_COLS, GRID_ROWS
from test_pipeline_e2e import completed

# Nome fictício, fora do léxico de canários.
NAME = "Otaviano Brandão Feitosa"
TURMA = {
    "name": "9º B",
    "grade_level": "9º Ano EF",
    "subject": "Matemática",
    "duration_minutes": 50,
    "student_count": 30,
    "noise_level": "low",
    "available_resources": ["printed_handouts"],
}


def photo(**cells):
    """Grade neutra (parede cinza média); `cells` troca regiões por (luma, sat, hue)."""
    grid = [[(120, 60, 200)] * GRID_COLS for _ in range(GRID_ROWS)]
    for region, value in cells.items():
        cols, rows = {
            "left_window": (range(0, 2), range(1, 7)),
            "left_window_2": (range(3, 5), range(1, 7)),
            "board": (range(5, 11), range(1, 7)),
            "board_glare": (range(6, 9), range(2, 4)),
            "floor": (range(GRID_COLS), range(10, 12)),
        }[region]
        for row in rows:
            for col in cols:
                grid[row][col] = value
    flat = [cell for row in grid for cell in row]
    return {
        "width": 1280,
        "height": 960,
        "luma": [c[0] for c in flat],
        "saturation": [c[1] for c in flat],
        "hue": [c[2] for c in flat],
        "faces_checked": True,
        "faces_found": 0,
    }


def turma(client, **changes):
    created = client.post("/api/classrooms", json=TURMA | changes)
    assert created.status_code == 201, created.text
    return created.json()["classroom"]


def test_room_reading_fills_what_the_photo_shows(client):
    room = turma(client)
    url = f"/api/classrooms/{room['id']}/room-reading"
    shot = photo(
        left_window=(250, 5, 0),
        left_window_2=(245, 10, 0),
        board=(200, 10, 0),
        floor=(150, 90, 30),
    )
    reading = client.post(url, json={"photos": [shot], "attested_no_people": True})
    assert reading.status_code == 200, reading.text
    body = reading.json()
    features = body["features"]
    assert (features["windows"], features["window_count"]) == ("left", 2)
    assert (features["floor"], features["lighting"], features["glare"]) == (
        "wood",
        "even",
        "none",
    )
    assert features["board"] and "whiteboard" in body["available_resources"]
    assert (features["rows"], features["cols"]) == seat_grid(30) == (5, 7)
    basis = {f["field"]: f["basis"] for f in body["findings"]}
    assert basis["windows"] == basis["floor"] == basis["board"] == "PHOTO"
    # O que não aparece em foto fica declarado, para o professor conferir.
    assert basis["door"] == basis["resources"] == basis["noise_level"] == "DECLARED"
    assert body["requires_human_review"] is True
    # A leitura só propõe: a turma continua como estava.
    assert client.get(f"/api/classrooms/{room['id']}").json()["classroom"] == room

    glare = photo(board=(200, 10, 0), board_glare=(250, 5, 0), floor=(140, 10, 0))
    body = client.post(
        url, json={"photos": [glare], "attested_no_people": True}
    ).json()
    assert (body["features"]["glare"], body["features"]["floor"]) == ("board", "tile")


def test_room_reading_respects_saved_layout_and_refuses_people(client):
    room = turma(client)
    url = f"/api/classrooms/{room['id']}/room-reading"
    saved = {"canvas": {"features": {"door": "left", "teacher_desk": False}}}
    assert client.put(f"/api/classrooms/{room['id']}/layout", json=saved).status_code == 200
    body = client.post(
        url, json={"photos": [photo()], "attested_no_people": True}
    ).json()
    assert (body["features"]["door"], body["features"]["teacher_desk"]) == ("left", False)

    unattested = client.post(url, json={"photos": [photo()]})
    assert unattested.status_code == 409
    assert unattested.json()["code"] == "PRIVACY_REVIEW_REQUIRED"
    crowded = client.post(
        url,
        json={"photos": [photo() | {"faces_found": 2}], "attested_no_people": True},
    )
    assert (crowded.status_code, crowded.json()["code"]) == (422, "ROOM_PHOTO_HAS_PEOPLE")
    broken = photo() | {"luma": [0] * 10}
    assert (
        client.post(url, json={"photos": [broken], "attested_no_people": True}).status_code
        == 422
    )
    assert client.post(url, json={"photos": [], "attested_no_people": True}).status_code == 422


def test_classroom_text_passes_the_privacy_gate(client, app):
    room = turma(
        client, notes=f"Sala da professora {NAME}, ramal 83 98888-1234. Fica ao lado da quadra."
    )
    assert room["notes"] == (
        "Sala da professora [DOCENTE], ramal [CONTATO_REMOVIDO]. Fica ao lado da quadra."
    )
    assert (room["name"], room["subject"]) == ("9º B", "Matemática")
    renamed = client.put(
        f"/api/classrooms/{room['id']}", json={"notes": f"Chave com a professora {NAME}."}
    ).json()["classroom"]
    assert "Otaviano" not in renamed["notes"]
    with sqlite3.connect(app.state.settings.database_path) as db:
        stored = " ".join(row[0] for row in db.execute("SELECT body FROM classrooms"))
    assert "Otaviano" not in stored and "98888" not in stored


def fields(room, **changes):
    return {
        "classroom_id": room["id"],
        "student_name": NAME,
        "cognitive_profile": "TEA nível 1",
        "teacher_observations": "Otaviano se perde quando o enunciado passa de três linhas.",
        "mastered_skills": json.dumps(["Contas armadas de soma e subtração"]),
        "barriers": json.dumps(
            ["Enunciado longo, com mais de uma pergunta", "Barulho do corredor", "Frações"]
        ),
        "supports": json.dumps(["Sentar perto do quadro"]),
        "sensory_triggers": json.dumps(["Sirene do intervalo"]),
        "reviewed": "true",
    } | changes


def test_teacher_written_profile(client, app):
    room = turma(client)
    preview = client.post("/api/students/preview-privacy", data=fields(room))
    assert preview.status_code == 200, preview.text
    draft = preview.json()
    assert draft["fields"]["teacher_observations"].startswith(draft["pseudonym"])
    assert draft["fields"]["barriers"][1] == "Barulho do corredor"

    blocked = client.post("/api/students", data=fields(room, reviewed="false"))
    assert (blocked.status_code, blocked.json()["code"]) == (409, "PRIVACY_REVIEW_REQUIRED")
    saved = client.post("/api/students", data=fields(room))
    assert saved.status_code == 201, saved.text
    student = saved.json()["student"]
    assert student["pseudonym"] == draft["pseudonym"]
    # O nome vira o pseudônimo do próprio perfil e não é gravado em lugar nenhum.
    assert student["teacher_observations"] == (
        f"{student['pseudonym']} se perde quando o enunciado passa de três linhas."
    )
    assert "Otaviano" not in saved.text and "Feitosa" not in saved.text
    with sqlite3.connect(app.state.settings.database_path) as db:
        rows = db.execute("SELECT body FROM students UNION ALL SELECT body FROM privacy_audits")
        assert "Otaviano" not in " ".join(row[0] for row in rows)

    gaps = student["gap_map"]
    assert gaps["mastered_skills"] == ["Contas armadas de soma e subtração"]
    assert [(p["topic"], p["barrier_type"]) for p in gaps["error_patterns"]] == [
        ("Enunciado longo, com mais de uma pergunta", "TEXT_COMPREHENSION"),
        ("Barulho do corredor", "SENSORY_OVERLOAD"),
        ("Frações", "PREREQUISITE_GAP"),
    ]
    assert all(
        p["evidence"][0]["source"] == "teacher_observation" for p in gaps["error_patterns"]
    )
    # O contrato pede de dois a quatro apoios: o que falta é completado e avisado.
    assert gaps["recommended_scaffolding"][0] == "Sentar perto do quadro"
    assert len(gaps["recommended_scaffolding"]) == 2
    assert "Apoios completados com sugestões gerais." in gaps["extraction_notes"]

    # Um perfil escrito pelo professor entra no teste da aula como os demais.
    accepted = client.post(
        "/api/simulations/run",
        json={
            "classroom_id": room["id"],
            "lesson_id": "les_demo_mat",
            "student_ids": [student["id"]],
        },
    )
    assert accepted.status_code == 202, accepted.text
    result = completed(client, accepted.json())
    feedback = result["parallel_feedback"]["students"][0]
    assert feedback["pseudonym"] == student["pseudonym"]
    assert any(p["severity"] != "OK" for p in feedback["friction_points"])


def test_profile_edit_keeps_identity(client):
    room = turma(client)
    student = client.post("/api/students", data=fields(room)).json()["student"]
    url = f"/api/students/{student['id']}"

    draft = client.post(
        "/api/students/preview-privacy",
        data={"student_id": student["id"], "student_name": NAME, "teacher_observations": "x"},
    ).json()
    assert draft["pseudonym"] == student["pseudonym"]

    change = {
        "student_name": NAME,
        "barriers": ["Perde o foco depois de dez minutos"],
        "supports": ["Pausa combinada", "Roteiro em passos", "Exemplo no quadro"],
        "teacher_observations": "Otaviano rende mais nas primeiras aulas.",
    }
    assert client.put(url, json=change).json()["code"] == "PRIVACY_REVIEW_REQUIRED"
    edited = client.put(url, json=change | {"reviewed": True})
    assert edited.status_code == 200, edited.text
    after = edited.json()["student"]
    assert (after["id"], after["pseudonym"]) == (student["id"], student["pseudonym"])
    assert after["teacher_observations"] == (
        f"{student['pseudonym']} rende mais nas primeiras aulas."
    )
    assert [(p["topic"], p["barrier_type"]) for p in after["gap_map"]["error_patterns"]] == [
        ("Perde o foco depois de dez minutos", "ATTENTION_REGULATION")
    ]
    assert after["gap_map"]["recommended_scaffolding"] == change["supports"]
    # Campo ausente mantém o que já estava.
    assert after["gap_map"]["mastered_skills"] == student["gap_map"]["mastered_skills"]
    assert after["sensory_triggers"] == student["sensory_triggers"]
    assert "Otaviano" not in edited.text
    listed = client.get("/api/students", params={"classroom_id": room["id"]}).json()["items"]
    assert after in listed

    assert client.put("/api/students/stu_tea", json={"reviewed": True}).status_code == 409
    assert client.put("/api/students/stu_nao_existe", json={"reviewed": True}).status_code == 404
