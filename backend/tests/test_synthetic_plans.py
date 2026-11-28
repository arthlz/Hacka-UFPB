import json

from app.db.seed import load_fixture
from app.privacy_gate.alias_registry import SessionAliasRegistry
from app.privacy_gate.anonymizer import ensure_safe, scrub
from app.privacy_gate.untrusted import injection_signal
from test_pipeline_e2e import PRESET_RUN, completed
from test_privacy_gate import pdf

PLANS = load_fixture("planos_sinteticos.json")


def texts(node):
    if isinstance(node, str):
        yield node
    elif isinstance(node, (dict, list)):
        for value in node.values() if isinstance(node, dict) else node:
            yield from texts(value)


def test_pairs_are_complete_and_fit_the_encounter():
    assert PLANS["schema_version"] == "1.0"
    ids = [case["id"] for case in PLANS["casos"]]
    assert len(set(ids)) == len(ids) == 3
    for case in PLANS["casos"]:
        assert case["material_id"] in PLANS["materiais"]
        # Mesma faixa de duração aceita pelo contexto da sala.
        assert 15 <= case["duracao_min"] <= 180
        assert all(case[key].strip() for key in ("objetivo", "condicoes", "habilidade"))
        assert case["criterio_de_revisao"].strip()
        for version in ("ruim", "bom"):
            steps = case[version]["etapas"]
            assert sum(step["min"] for step in steps) == case["duracao_min"], (
                case["id"],
                version,
            )
            assert all(step["min"] > 0 and step["acao"].strip() for step in steps)
            assert case[version]["avaliacao"].strip()


def test_plans_carry_no_personal_data_or_instructions():
    ensure_safe(json.dumps(PLANS, ensure_ascii=False))
    for text in texts(PLANS):
        assert injection_signal(text) is None, text
        for scope in ("lesson", "student"):
            audit = scrub(text, SessionAliasRegistry(scope=scope))
            assert (audit.sanitized_text, audit.entity_counts) == (text, {}), text


def test_each_case_can_start_an_execution(client):
    for case in PLANS["casos"]:
        material = PLANS["materiais"][case["material_id"]]
        source = material["titulo"] + "\n" + material["texto"]
        uploaded = client.post(
            "/api/lessons/upload", files={"file": ("material.pdf", pdf(source))}
        )
        assert uploaded.status_code == 201, uploaded.text
        lesson = uploaded.json()["lesson"]
        page = " ".join(lesson["pages"][0]["sanitized_text"].split())
        assert page == " ".join(source.split())
        form = PRESET_RUN | {
            "lesson_id": lesson["id"],
            "reviewed": True,
            "intent": {
                "stage": case["turma"],
                "learning_objective": case["objetivo"],
                "curriculum_skill": case["habilidade"],
            },
            "encounter": {
                "duration_minutes": case["duracao_min"],
                "notes": case["condicoes"],
            },
        }
        body = completed(client, client.post("/api/simulations/run", json=form).json())
        assert body["intent"]["learning_objective"] == case["objetivo"]
        assert body["encounter"]["notes"] == case["condicoes"]
        assert body["classroom"]["duration_minutes"] == case["duracao_min"]
        assert body["judge_output"]["plan_total_minutes"] <= case["duracao_min"]
