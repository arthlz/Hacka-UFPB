import json
import sqlite3

import pytest
from app.config import Settings
from app.db.seed import load_fixture
from app.main import create_app
from app.schemas.classroom import ClassroomContext
from fastapi.testclient import TestClient
from test_pipeline_e2e import PRESET_RUN, completed
from test_privacy_gate import pdf

INTENT = {
    "schema_version": "1.0",
    "stage": "9º Ano EF",
    "subject": "Matemática",
    "theme": "Números racionais",
    "learning_objective": "Resolver problemas com fração de uma quantidade.",
    "curriculum_skill": "EF09MA04",
    "assessment_evidence": "Resolução individual da questão 2 da receita.",
}
ROOM_MAP = {
    "zones": [
        {
            "id": "porta",
            "label": "Fileira da porta",
            "condition": "ruído perto da porta",
        },
        {"id": "quadro", "label": "Frente", "condition": None},
    ],
    "placements": [
        {
            "student_id": "stu_tea",
            "seat": None,
            "zone_id": "quadro",
            "group": "dupla 3",
            "description": "próxima ao quadro",
        }
    ],
    "resources": [{"resource": "printed_handouts", "quantity": 19, "used_by": "dupla"}],
    "canvas": {"avatars": {"stu_tea": {"x": 120, "y": 40}}},
}
BASE = {
    "kind": "BASE",
    "title": "Folha da turma",
    "content": {
        "statement": "Resolva 2(x - 3)/4 + 1/2 = 5.",
        "instructions": ["Mostre cada passo."],
        "supports": [],
    },
}
RATIONALE = "Identifica os dados e precisa retomar fração de uma quantidade."


def run(client, **extra):
    response = client.post("/api/simulations/run", json=PRESET_RUN | extra)
    assert response.status_code == 202, response.text
    return completed(client, response.json())


def activity_for(client, body, **extra):
    page = next(
        p for p in body["judge_output"]["page_by_page_plan"] if p["micro_adaptations"]
    )
    form = {
        "title": "Resolução individual",
        "page_index": page["page_index"],
        "grouping": "individual",
        "adaptation_ids": [page["micro_adaptations"][0]["id"]],
    }
    response = client.post(
        f"/api/simulations/{body['id']}/activities", json=form | extra
    )
    assert response.status_code == 201, response.text
    return response.json()


def adapted(body, base_id):
    student = next(s for s in body["students"] if s["id"] == "stu_defasagem")
    return {
        "kind": "ADAPTED",
        "title": "Folha com exemplo guiado",
        "base_sheet_id": base_id,
        "recipients": ["stu_defasagem"],
        "applied_supports": ["Exemplo guiado com outros valores"],
        "content": BASE["content"] | {"supports": ["Exemplo: 1/2 de 8 = 4."]},
        "teacher_view": {
            "evidence": [student["gap_map"]["error_patterns"][0]["evidence"][0]],
            "rationale": RATIONALE,
        },
    }


def canaries():
    for values in load_fixture("pii_canaries.json").values():
        if isinstance(values, list):
            yield from values


def test_approved_sheet_reopens_after_restart(tmp_path):
    settings = Settings(database_path=tmp_path / "aula.sqlite")
    with TestClient(create_app(settings)) as client:
        body = run(client)
        sid = body["id"]
        activity = activity_for(client, body)
        sheets = f"/api/activities/{activity['id']}/sheets"
        origin = {"material_id": "les_demo_mat", "page_index": activity["page_index"]}
        base = client.post(sheets, json=BASE | {"origin": origin}).json()
        version = client.post(sheets, json=adapted(body, base["id"])).json()
        assert (base["status"], version["status"]) == ("DRAFT", "DRAFT")
        assert version["recipient_pseudonyms"] == ["[ALUNO_C]"]
        assert version["teacher_view"]["evidence"][0]["question_id"] == "Q4"
        compared = client.get(f"/api/simulations/{sid}/materials").json()
        assert compared["activities"] == [
            {"activity": activity, "sheets": [base, version]}
        ]
        # Rascunho não vira cópia do estudante.
        copy_url = f"/api/sheets/{version['id']}/student-copy"
        assert client.get(copy_url).status_code == 409
        approved = client.post(f"/api/sheets/{version['id']}/approve").json()
        assert approved["status"] == "APPROVED" and approved["approved_at"]
        assert client.post(f"/api/sheets/{version['id']}/approve").json() == approved
        edit = client.put(f"/api/sheets/{version['id']}", json={"title": "Outra"})
        assert edit.status_code == 409
        copy = client.get(copy_url).json()
        assert set(copy) == {
            "schema_version",
            "sheet_id",
            "title",
            "content",
            "approved_at",
        }
        assert copy["content"] == approved["content"]
        assert RATIONALE not in json.dumps(copy, ensure_ascii=False)

    with TestClient(create_app(settings)) as client:
        reopened = client.get(
            f"/api/simulations/{sid}/materials", params={"status": "APPROVED"}
        ).json()
        assert reopened["activities"] == [{"activity": activity, "sheets": [approved]}]
        assert client.get(copy_url).json() == copy
        assert client.get(f"/api/simulations/{sid}").json() == body
        # Uma nova simulação preserva a anterior e começa sem materiais produzidos.
        again = run(client)
        assert again["id"] != sid
        assert client.get(f"/api/simulations/{sid}").json() == body
        produced = client.get(f"/api/simulations/{again['id']}/materials").json()
        assert produced["activities"] == []

    # O banco recusa a alteração mesmo fora da API.
    with (
        sqlite3.connect(settings.database_path) as db,
        pytest.raises(sqlite3.IntegrityError),
    ):
        db.execute("UPDATE sheets SET body='{}' WHERE id=?", (version["id"],))


def test_sheet_and_activity_rules(client):
    body = run(client)
    sid = body["id"]
    activity = activity_for(client, body)
    # A mesma página comporta outra atividade, com folhas próprias.
    other = activity_for(client, body, title="Leitura em dupla", grouping="dupla")
    assert (other["page_index"], other["position"]) == (activity["page_index"], 2)
    sheets = f"/api/activities/{activity['id']}/sheets"
    key = {"Idempotency-Key": "folha-base"}
    base = client.post(sheets, json=BASE, headers=key).json()
    assert client.post(sheets, json=BASE, headers=key).json()["id"] == base["id"]
    reused = client.post(sheets, json=BASE | {"title": "Outra"}, headers=key)
    assert reused.status_code == 409
    foreign = client.post(f"/api/activities/{other['id']}/sheets", json=BASE).json()
    version = adapted(body, base["id"])
    for bad in (
        version | {"base_sheet_id": None},
        version | {"base_sheet_id": foreign["id"]},
        version | {"recipients": []},
        version | {"recipients": ["stu_inexistente"]},
        BASE | {"recipients": ["stu_tea"]},
        BASE | {"content": {}},
        BASE | {"origin": {"material_id": "les_outra"}},
        BASE | {"origin": {"material_id": "les_demo_mat", "page_index": 99}},
    ):
        assert client.post(sheets, json=bad).status_code == 422, bad
    version = client.post(sheets, json=version).json()
    # Uma versão pode servir a vários alunos enquanto é rascunho.
    several = {"recipients": ["stu_defasagem", "stu_dislexia"]}
    edited = client.put(f"/api/sheets/{version['id']}", json=several).json()
    assert edited["recipient_pseudonyms"] == ["[ALUNO_C]", "[ALUNO_B]"]
    emptied = client.put(f"/api/sheets/{version['id']}", json={"recipients": []})
    assert emptied.status_code == 422
    assert client.post(f"/api/sheets/{version['id']}/approve").status_code == 200
    # A aprovada não muda; a correção nasce como nova versão.
    revised = client.post(
        sheets, json=adapted(body, base["id"]) | {"derived_from": version["id"]}
    ).json()
    assert (revised["status"], revised["derived_from"]) == ("DRAFT", version["id"])
    assert client.delete(f"/api/sheets/{base['id']}").status_code == 409
    listed = client.get(sheets, params={"status": "APPROVED"}).json()
    assert [s["id"] for s in listed["items"]] == [version["id"]]
    for sheet in (revised, version, base):
        assert client.delete(f"/api/sheets/{sheet['id']}").status_code == 200
    assert client.get(sheets).json()["total"] == 0

    elsewhere = next(
        p["page_index"]
        for p in body["lesson"]["pages"]
        if p["page_index"] != activity["page_index"]
    )
    for bad in (
        {"title": "Fora do documento", "page_index": 99},
        {"title": "Adaptação inexistente", "adaptation_ids": ["ma_inexistente"]},
        {
            "title": "Adaptação de outra página",
            "page_index": elsewhere,
            "adaptation_ids": activity["adaptation_ids"],
        },
    ):
        response = client.post(f"/api/simulations/{sid}/activities", json=bad)
        assert response.status_code == 422, bad
    assert client.delete(f"/api/activities/{activity['id']}").status_code == 200
    remaining = client.get(f"/api/simulations/{sid}/activities").json()
    assert [a["id"] for a in remaining["items"]] == [other["id"]]
    # Excluir a execução retira atividades e folhas da consulta.
    assert client.delete(f"/api/simulations/{sid}").status_code == 200
    for route in (
        f"/api/sheets/{foreign['id']}",
        f"/api/activities/{other['id']}",
        f"/api/simulations/{sid}/materials",
    ):
        assert client.get(route).status_code == 404


def test_run_preserves_what_it_used(client):
    layout = "/api/classrooms/cls_restrita/layout"
    assert client.put(layout, json=ROOM_MAP).json()["room_map"] == ROOM_MAP
    encounter = {
        "present_count": 30,
        "duration_minutes": 40,
        "teaching_assistant_present": True,
        "available_resources": ["whiteboard", "printed_handouts", "projector"],
        "notes": "Projetor emprestado só neste encontro.",
    }
    body = run(client, intent=INTENT, encounter=encounter)
    assert body["intent"] == INTENT
    room = body["classroom"]
    assert (room["student_count"], room["duration_minutes"]) == (30, 40)
    assert (
        room["teaching_assistant_present"]
        and "projector" in room["available_resources"]
    )
    plan = body["judge_output"]
    assert (
        plan["context_fingerprint"] == ClassroomContext(**room).constraint_fingerprint()
    )
    assert plan["plan_total_minutes"] <= 40
    assert body["encounter"]["room_map_origin"] == "HABITUAL"
    assert body["encounter"]["room_map"] == ROOM_MAP
    # O ajuste vale para o encontro. A sala habitual continua como estava.
    habitual = client.get("/api/classrooms/cls_restrita").json()["classroom"]
    assert (habitual["student_count"], habitual["duration_minutes"]) == (38, 50)

    lesson, exam = body["materials"]
    assert (lesson["material_id"], lesson["role"], lesson["origin"]) == (
        "les_demo_mat",
        "LESSON",
        "PRESET",
    )
    assert (exam["material_id"], exam["role"]) == ("exam_demo_01", "EVIDENCE")
    assert {(at["student_id"], at["question_id"]) for at in exam["locators"]} >= {
        ("stu_tea", "Q3"),
        ("stu_defasagem", "Q4"),
    }

    # Editar a sala e o mapa depois não altera a execução anterior.
    client.put("/api/classrooms/cls_restrita", json={"duration_minutes": 45})
    client.put(layout, json={})
    assert client.get(f"/api/simulations/{body['id']}").json() == body
    # Mesmo documento, outra intenção: outra execução com resultado próprio.
    goal = {"learning_objective": "Escrever uma receita com frações."}
    other = run(client, intent=INTENT | goal)
    assert other["id"] != body["id"]
    assert other["classroom"]["duration_minutes"] == 45
    assert other["encounter"]["room_map"]["placements"] == []
    history = client.get("/api/simulations", params={"lesson_id": "les_demo_mat"})
    assert [item["id"] for item in history.json()["items"]] == [other["id"], body["id"]]
    unused = client.get("/api/simulations", params={"lesson_id": "les_outra"})
    assert unused.json()["total"] == 0
    # A troca de sala leva a intenção e deixa os ajustes do encontro anterior.
    switch = {"base_simulation_id": body["id"], "target_classroom_id": "cls_completa"}
    moved = client.post("/api/simulations/switch-context", json=switch)
    moved = completed(client, moved.json())
    assert moved["intent"] == INTENT and moved["encounter"] is None
    assert moved["classroom"]["student_count"] == 28


def test_execution_from_before_the_extension_lists_its_materials(client, app):
    body = run(client)
    with sqlite3.connect(app.state.db.path) as db:
        db.execute(
            "UPDATE simulations SET body=json_remove(body,"
            "'$.intent','$.encounter','$.materials','$.planning_audit_id') WHERE id=?",
            (body["id"],),
        )
    old = client.get(f"/api/simulations/{body['id']}").json()
    assert "materials" not in old
    view = client.get(f"/api/simulations/{body['id']}/materials").json()
    assert view["intent"] is None
    assert [m["role"] for m in view["used"]] == ["LESSON", "EVIDENCE"]
    activity = activity_for(client, old)
    sheets = f"/api/activities/{activity['id']}/sheets"
    origin = {"origin": {"material_id": "exam_demo_01", "question_id": "Q4"}}
    assert client.post(sheets, json=BASE | origin).status_code == 201


def test_teacher_text_is_pseudonymized_before_storage(client, app, caplog):
    raw = load_fixture("presets.json")["demo_live_input"]["teacher_observations"]
    name = load_fixture("pii_canaries.json")["names"][1]
    assert name in raw
    responses = []

    def send(method, route, payload):
        response = client.request(method, route, json=payload)
        responses.append(response.text)
        assert response.status_code < 300, response.text
        return response.json()

    described = ROOM_MAP["placements"][0] | {"description": raw}
    canvas = {"avatars": {"stu_tea": {"label": raw}}, "selected": "stu_tea"}
    layout = send(
        "PUT",
        "/api/classrooms/cls_restrita/layout",
        ROOM_MAP | {"placements": [described], "canvas": canvas},
    )
    # Ids opacos atravessam o Privacy Gate sem alteração.
    assert layout["room_map"]["canvas"]["selected"] == "stu_tea"
    assert layout["room_map"]["placements"][0]["student_id"] == "stu_tea"
    form = {
        "intent": INTENT | {"learning_objective": raw},
        "encounter": {"notes": raw},
    }
    job = send("POST", "/api/simulations/run", PRESET_RUN | form)
    body = completed(client, job)
    assert "[CPF_REMOVIDO]" in body["intent"]["learning_objective"]
    assert "[CPF_REMOVIDO]" in body["encounter"]["notes"]
    activity = send(
        "POST",
        f"/api/simulations/{body['id']}/activities",
        {"title": "Leitura em dupla", "description": raw},
    )
    sheet = send(
        "POST",
        f"/api/activities/{activity['id']}/sheets",
        BASE
        | {
            "content": {"statement": raw, "blocks": [{"text": raw}]},
            "teacher_view": {
                "observations": raw,
                "evidence": [{"source": "teacher_observation", "excerpt": raw}],
            },
        },
    )
    assert "[CPF_REMOVIDO]" in sheet["content"]["blocks"][0]["text"]
    edited = send("PUT", f"/api/sheets/{sheet['id']}", {"applied_supports": [raw]})
    # Chave de objeto livre não passa pelo scrub; a sentinela barra a gravação.
    blocked = client.put(
        "/api/classrooms/cls_restrita/layout", json={"canvas": {name: 1}}
    )
    assert (blocked.status_code, blocked.json()["code"]) == (422, "PRIVACY_GATE_FAILED")
    responses.append(blocked.text)

    with sqlite3.connect(app.state.db.path) as db:
        dump = "\n".join(db.iterdump())
        audits = {
            row[0]
            for row in db.execute(
                "SELECT id FROM privacy_audits WHERE json_extract(body,'$.scope')='planning'"
            )
        }
    assert {
        layout["anonymization_audit_id"],
        body["planning_audit_id"],
        activity["anonymization_audit_id"],
        sheet["anonymization_audit_id"],
        edited["anonymization_audit_id"],
    } == audits
    sinks = "\n".join(responses) + json.dumps(body, ensure_ascii=False) + dump
    sinks = (sinks + caplog.text).casefold()
    assert all(canary.casefold() not in sinks for canary in canaries())


def test_sheet_and_document_feed_another_lesson(client):
    body = run(client)
    activity = activity_for(client, body)
    base = client.post(f"/api/activities/{activity['id']}/sheets", json=BASE).json()
    sheet = {"material_id": base["id"], "note": "Folha da aula anterior"}
    draft = client.post(
        "/api/simulations/run", json=PRESET_RUN | {"references": [sheet]}
    )
    assert draft.status_code == 409
    assert client.post(f"/api/sheets/{base['id']}/approve").status_code == 200
    uploaded = client.post(
        "/api/lessons/upload",
        files={"file": ("lista.pdf", pdf("Lista de exercícios\nResolva 1) 3/4 de 20"))},
    ).json()["lesson"]
    references = {"references": [sheet, {"material_id": uploaded["id"]}]}
    unreviewed = client.post("/api/simulations/run", json=PRESET_RUN | references)
    assert unreviewed.status_code == 409
    assert unreviewed.json()["code"] == "PRIVACY_REVIEW_REQUIRED"
    second = run(client, **references, reviewed=True)
    assert [(m["kind"], m["role"]) for m in second["materials"]] == [
        ("LESSON", "LESSON"),
        ("EXAM", "EVIDENCE"),
        ("SHEET", "REFERENCE"),
        ("LESSON", "REFERENCE"),
    ]
    used_sheet, used_document = second["materials"][2:]
    assert used_sheet["note"] == "Folha da aula anterior"
    assert used_sheet["snapshot"] == {
        "title": base["title"],
        "content": base["content"],
    }
    assert used_document["snapshot"] == uploaded
    view = client.get(f"/api/simulations/{second['id']}/materials").json()
    assert [m["material_id"] for m in view["used"]][2:] == [base["id"], uploaded["id"]]
    assert all("snapshot" not in m for m in view["used"])
    for references, status in (
        ([{"material_id": "les_demo_mat"}], 422),
        ([sheet, sheet], 422),
        ([{"material_id": "les_inexistente"}], 404),
        ([{"material_id": "sht_inexistente"}], 404),
    ):
        form = PRESET_RUN | {"references": references}
        assert client.post("/api/simulations/run", json=form).status_code == status


def test_room_map_rules(client):
    empty = client.get("/api/classrooms/cls_restrita/layout").json()
    assert empty["updated_at"] is None and empty["room_map"]["placements"] == []
    assert client.get("/api/classrooms/cls_inexistente/layout").status_code == 404
    fields = {
        "classroom_id": "cls_completa",
        "cognitive_profile": "TDAH combinado",
        "teacher_observations": "Perde o foco após quatro linhas de texto.",
        "reviewed": "true",
    }
    student = client.post("/api/students", data=fields).json()["student"]
    seat = {"student_id": student["id"], "group": "dupla 1"}
    restricted = "/api/classrooms/cls_restrita/layout"
    for bad in (
        {"placements": [seat]},  # perfil de outra sala
        {"placements": [seat | {"zone_id": "fundo"}]},  # zona fora do mapa
        {"placements": [{"student_id": "stu_tea"}] * 2},
        {"zones": [{"id": "a", "label": "A"}] * 2},
    ):
        assert client.put(restricted, json=bad).status_code == 422, bad
    form = PRESET_RUN | {"encounter": {"room_map": {"placements": [seat]}}}
    assert client.post("/api/simulations/run", json=form).status_code == 422
    equipped = "/api/classrooms/cls_completa/layout"
    saved = client.put(equipped, json={"placements": [seat, {"student_id": "stu_tea"}]})
    assert saved.status_code == 200 and saved.json()["updated_at"]
    # O mapa do encontro prevalece sobre o habitual, só naquela execução.
    today = {"placements": [{"student_id": "stu_tea", "description": "perto da porta"}]}
    form = PRESET_RUN | {
        "classroom_id": "cls_completa",
        "encounter": {"room_map": today},
    }
    body = completed(client, client.post("/api/simulations/run", json=form).json())
    assert body["encounter"]["room_map_origin"] == "ENCOUNTER"
    assert [p["student_id"] for p in body["encounter"]["room_map"]["placements"]] == [
        "stu_tea"
    ]
    # Perfil removido sai do mapa habitual.
    assert client.delete(f"/api/students/{student['id']}").status_code == 200
    kept = client.get(equipped).json()["room_map"]["placements"]
    assert [p["student_id"] for p in kept] == ["stu_tea"]
