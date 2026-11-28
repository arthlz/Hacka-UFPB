import pytest
from app.agents.constraints import validate_output
from app.schemas.classroom import ClassroomContext
from app.schemas.simulation import JudgeSynthesisOutput
from test_pipeline_e2e import PRESET_RUN, completed


@pytest.fixture(scope="module")
def result(tmp_path_factory):
    from app.config import Settings
    from app.main import create_app
    from fastapi.testclient import TestClient

    app = create_app(
        Settings(database_path=tmp_path_factory.mktemp("constraints") / "test.db")
    )
    with TestClient(app) as client:
        return completed(
            client, client.post("/api/simulations/run", json=PRESET_RUN).json()
        )


@pytest.mark.parametrize(
    "instruction,rule",
    [
        ("Utilize o quiz online.", "NO_INTERNET_APPS"),
        ("Use o projetor.", "NO_PROJECTOR_VISUAL"),
        ("Distribua tablets.", "NO_INDIVIDUAL_DEVICES"),
        ("Ligue a caixa de som.", "NO_AUDIO_WITHOUT_SYSTEM"),
        ("Faça atendimento individual por 10 min.", "NO_LONG_1ON1"),
        ("Encaminhar ao AEE agora.", "NO_SPECIALIST_REQUIRED"),
        ("Confirmar TEA.", "NO_NEW_MEDICAL_DIAGNOSIS"),
        ("Retirar para local silencioso.", "QUIET_ROOM_REQUIRED"),
        ("Imprimir uma ficha.", "NO_PRINT_WITHOUT_HANDOUTS"),
    ],
)
def test_deterministic_veto(result, instruction, rule):
    ctx = ClassroomContext(
        **(result["classroom"] | {"available_resources": ["whiteboard"]})
    )
    plan = JudgeSynthesisOutput(**result["judge_output"])
    plan.page_by_page_plan[1].micro_adaptations[0].concrete_instruction = instruction
    assert rule in {
        v.rule_id
        for v in validate_output(
            plan, ctx, set(range(1, 7)), {s["pseudonym"] for s in result["students"]}
        )
    }


def test_resource_time_and_references(result):
    ctx = ClassroomContext(**result["classroom"])
    plan = JudgeSynthesisOutput(**result["judge_output"])
    plan.plan_total_minutes = 99
    action = plan.page_by_page_plan[0].micro_adaptations[0]
    action.target_pseudonyms = ["[DESCONHECIDO]"]
    action.page_index = 123
    action.required_resources = ["internet"]
    rules = {
        v.rule_id
        for v in validate_output(
            plan, ctx, set(range(1, 7)), {s["pseudonym"] for s in result["students"]}
        )
    }
    assert rules >= {
        "TIME_BUDGET",
        "UNKNOWN_TARGET",
        "UNKNOWN_PAGE",
        "UNAVAILABLE_RESOURCE",
    }


def test_repair_before_publish(client, app, monkeypatch):
    generate = app.state.provider.generate

    async def propose(schema, payload, factory):
        result = await generate(schema, payload, factory)
        if schema is JudgeSynthesisOutput:
            result.page_by_page_plan[0].micro_adaptations[
                0
            ].action_title = "Distribua tablets."
        return result

    monkeypatch.setattr(app.state.provider, "generate", propose)
    body = completed(
        client, client.post("/api/simulations/run", json=PRESET_RUN).json()
    )
    assert body["judge_output"]["constraint_violations"][0]["action"] == "repaired"
    assert (
        "tablets"
        not in body["judge_output"]["page_by_page_plan"][0]["micro_adaptations"][0][
            "action_title"
        ]
    )
    assert any(
        p["linked_exam_evidence"] and p["linked_exam_evidence"]["source"] == "exam"
        for s in body["parallel_feedback"]["students"]
        for p in s["friction_points"]
    )
