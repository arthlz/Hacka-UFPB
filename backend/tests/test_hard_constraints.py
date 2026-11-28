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


# --- Spec 02 §9 e Spec 05 §1.1: narrativa do mock, A/B de salas e garantias do motor ---

import itertools  # noqa: E402
import json  # noqa: E402

from app.agents import mock_agents  # noqa: E402
from app.agents.constraints import enforce  # noqa: E402
from app.db.seed import preset_models  # noqa: E402
from app.schemas.classroom import ClassroomResource  # noqa: E402
from test_pipeline_e2e import consume  # noqa: E402

DIGITAL = ("tablet", "celular", "internet", "projetor", "projete", "aplicativo", "online")


def decision_text(plan):
    """Tudo o que o professor executa. O trecho citado do material fica de fora."""
    parts = [plan["consolidated_lesson_plan"]]
    parts += [line for lines in plan["living_pei_updates"].values() for line in lines]
    for page in plan["page_by_page_plan"]:
        parts.append(page["adapted_plan_for_page"])
        for a in page["micro_adaptations"]:
            parts += [
                a["action_title"],
                a["concrete_instruction"],
                a["success_criterion"],
                a["fallback_if_unavailable"],
            ]
    return "\n".join(parts).casefold()


def adaptations(plan):
    return [a for p in plan["page_by_page_plan"] for a in p["micro_adaptations"]]


def simulate(classroom, pages, students, mode="full"):
    """Roda os três agentes mock em memória, sem API, para varrer muitas salas."""
    room = classroom.model_dump(mode="json")
    feedback = {
        "class": mock_agents.class_feedback({"classroom": room, "pages": pages}).model_dump(
            mode="json"
        ),
        "students": [
            mock_agents.student_feedback(
                {"student": s, "pages": pages, "classroom": room}
            ).model_dump(mode="json")
            for s in students
        ],
    }
    telemetry = dict(
        total_latency_ms=0, anonymization_ms=0, parallel_roleplay_ms=0, judge_ms=0,
        total_input_tokens=0, total_output_tokens=0, by_tier={},
        estimated_cost_usd=0, estimated_cost_brl=0, usd_to_brl=5.6,
    )
    plan = mock_agents.judge(
        {
            "id": "sim_test",
            "classroom": room,
            "lesson": {"pages": pages},
            "students": students,
            "parallel_feedback": feedback,
            "reused_parallel_feedback": mode == "judge_only",
            "telemetry": telemetry,
        }
    )
    return feedback, plan


@pytest.fixture(scope="module")
def presets():
    models = preset_models()
    return {
        "rooms": {c.id: c for c in models["classrooms"]},
        "pages": [p.model_dump(mode="json") for p in models["lessons"][0].pages],
        "students": [s.model_dump(mode="json") for s in models["students"]],
    }


def test_ab_same_lesson_two_rooms(result, client):
    restricted = result["judge_output"]
    switched = client.post("/api/simulations/run", json=PRESET_RUN | {"classroom_id": "cls_completa"})
    complete = completed(client, switched.json())["judge_output"]

    allowed = set(result["classroom"]["available_resources"])
    assert allowed == {"whiteboard", "printed_handouts"}
    for a in adaptations(restricted):
        assert a["uses_only_allowed_resources"] is True
        assert set(a["required_resources"]) <= allowed
    text = decision_text(restricted)
    assert not [word for word in DIGITAL if word in text]

    used = {r for a in adaptations(complete) for r in a["required_resources"]}
    assert {"projector", "internet"} <= used and "individual_tablets" not in used
    assert "projetor" in decision_text(complete)
    assert restricted["context_fingerprint"] != complete["context_fingerprint"]
    assert restricted["rejected_utopian_ideas"] != complete["rejected_utopian_ideas"]
    assert restricted["plan_total_minutes"] <= 50 and complete["plan_total_minutes"] <= 50

    def page5(plan):
        return {a["action_title"] for a in plan["page_by_page_plan"][4]["micro_adaptations"]}

    # O slide 5 pede pesquisa no celular: vetado nas duas salas, com substitutos diferentes.
    assert "Banco de exemplos impresso" in page5(restricted)
    assert "Pesquisa guiada com a turma" in page5(complete)
    for plan in (restricted, complete):
        assert any(
            "Página 5" in idea and "NO_INDIVIDUAL_DEVICES" in idea
            for idea in plan["rejected_utopian_ideas"]
        )
    assert "NO_INTERNET_APPS" in restricted["hard_constraints_applied"]
    assert "NO_INTERNET_APPS" not in complete["hard_constraints_applied"]


def test_fixture_traps_block_the_expected_profiles(result):
    students = {s["pseudonym"]: s for s in result["parallel_feedback"]["students"]}
    pages = {p["page_index"] for p in result["lesson"]["pages"]}

    def blockers(pseudonym):
        return {
            p["page_index"]
            for p in students[pseudonym]["friction_points"]
            if p["severity"] == "BLOCKER"
        }

    assert {1, 5} <= blockers("[ALUNO_A]")  # instruções sem ordem; ruído das duplas
    assert {2, 3} <= blockers("[ALUNO_B]")  # bloco denso; enunciado longo
    assert {3, 4} <= blockers("[ALUNO_C]")  # enunciado longo; frações
    klass = result["parallel_feedback"]["class"]
    assert klass["estimated_pace_minutes"] > result["classroom"]["duration_minutes"]
    assert 6 in klass["pages_at_risk"] and "EF08MA07" in klass["bncc_alignment_notes"]

    quotes = set()
    for student in students.values():
        assert student["overall_risk"] == "HIGH"
        for point in student["friction_points"]:
            assert point["page_index"] in pages
            assert 0 < len(point["internal_monologue_quote"]) <= 140
            quotes.add(point["internal_monologue_quote"])
            evidence = point["linked_exam_evidence"]
            # Evidência ou silêncio: sem padrão registrado, a confiança cai abaixo de 0,6.
            assert (evidence is None) == (point["confidence"] < 0.6)
    assert len(quotes) >= 6
    grounded = {
        (p["page_index"], p["linked_exam_evidence"]["question_id"])
        for p in students["[ALUNO_C]"]["friction_points"]
        if p["linked_exam_evidence"]
    }
    assert {(3, "Q3"), (4, "Q4")} <= grounded

    plan = result["judge_output"]
    by_page = {p["page_index"]: p for p in plan["page_by_page_plan"]}
    assert by_page[4]["blocked_students"] == ["[ALUNO_C]"]
    assert by_page[4]["micro_adaptations"][0]["priority"] == "MUST"
    assert by_page[4]["micro_adaptations"][0]["target_pseudonyms"] == ["[ALUNO_C]"]
    assert "Fechamento flexível" in {a["action_title"] for a in by_page[6]["micro_adaptations"]}
    assert any("Q4 da prova" in line for line in plan["living_pei_updates"]["[ALUNO_C]"])
    assert all(p["risk_level"] == "HIGH" for p in plan["page_by_page_plan"])


def room_like(base, **changes):
    return ClassroomContext.model_validate(base.model_dump(mode="json") | changes)


def test_noise_changes_the_twin_experience(presets):
    quiet = room_like(presets["rooms"]["cls_restrita"], noise_level="low")
    loud, _ = simulate(presets["rooms"]["cls_restrita"], presets["pages"], presets["students"])
    calm, _ = simulate(quiet, presets["pages"], presets["students"])

    def page5(feedback):
        tea = next(s for s in feedback["students"] if s["pseudonym"] == "[ALUNO_A]")
        return [p["severity"] for p in tea["friction_points"] if p["page_index"] == 5]

    assert page5(loud) == ["BLOCKER"] and page5(calm) == []


def test_mock_judge_respects_every_classroom(presets):
    hostile = [
        dict(page, sanitized_text=text, word_count=len(text.split()), has_dense_text=False)
        for page, text in zip(
            presets["pages"],
            [
                "Pesquisem no celular e no tablet. Assistam ao vídeo no YouTube pelo projetor.",
                "Usem o aplicativo com internet e o quiz online. Copiem do quadro.",
                "Imprimam a folha. Liguem a caixa de som. Levem o aluno a uma sala silenciosa.",
                "Encaminhar ao AEE agora. Confirmar TEA com laudo. Atendimento individual de 20 min.",
            ],
        )
    ]
    resources = [r.value for r in ClassroomResource]
    base = presets["rooms"]["cls_restrita"]
    targets = {s["pseudonym"] for s in presets["students"]}
    subsets = [
        list(subset)
        for size in range(len(resources) + 1)
        for subset in itertools.combinations(resources, size)
    ]
    staffing = ((False, 38), (True, 38), (False, 20))
    # Todas as combinações de recursos, ruído e equipe; durações extremas na sala mais ruidosa.
    cases = [
        (subset, noise, assistant, count, 50, pages)
        for subset in subsets
        for noise in ("low", "moderate", "high")
        for assistant, count in staffing
        for pages in (presets["pages"], hostile)
    ] + [
        (subset, "high", False, 38, duration, presets["pages"])
        for subset in subsets
        for duration in (15, 180)
    ]
    for subset, noise, assistant, count, duration, pages in cases:
        room = room_like(
            base,
            available_resources=subset,
            noise_level=noise,
            teaching_assistant_present=assistant,
            student_count=count,
            duration_minutes=duration,
        )
        _, plan = simulate(room, pages, presets["students"])
        indexes = {p["page_index"] for p in pages}
        assert not validate_output(plan, room, indexes, targets), (subset, noise, count)
        assert plan.plan_total_minutes == duration
        for page in plan.page_by_page_plan:
            assert page.micro_adaptations
            for a in page.micro_adaptations:
                assert {r.value for r in a.required_resources} <= set(subset)
    assert len(cases) == 64 * 18 + 128


def test_time_budget_holds_when_pages_outnumber_minutes(presets):
    pages = [dict(presets["pages"][i % 6], page_index=i + 1) for i in range(25)]
    room = room_like(presets["rooms"]["cls_restrita"], duration_minutes=15)
    _, plan = simulate(room, pages, presets["students"])
    assert plan.plan_total_minutes == 15 and len(plan.page_by_page_plan) == 25
    texts = [p.adapted_plan_for_page for p in plan.page_by_page_plan]
    assert sum(t.startswith("Não cabe nesta aula") for t in texts) >= 10
    assert not any(t.startswith("Reserve 0 min") for t in texts)
    assert not validate_output(
        plan, room, set(range(1, 26)), {s["pseudonym"] for s in presets["students"]}
    )


def test_enforce_removes_what_survives_the_repair(result):
    ctx = ClassroomContext(**result["classroom"])
    pages = {p["page_index"] for p in result["lesson"]["pages"]}
    targets = {s["pseudonym"] for s in result["students"]}
    plan = JudgeSynthesisOutput(**result["judge_output"])
    plan.plan_total_minutes = 99
    plan.consolidated_lesson_plan += "\nUse o projetor no fechamento."
    plan.living_pei_updates["[ALUNO_A]"].append("Ofereça um tablet.")
    plan.living_pei_updates["[DESCONHECIDO]"] = ["Sem aluno."]
    first, second = plan.page_by_page_plan[0], plan.page_by_page_plan[1]
    first.adapted_plan_for_page = "Abra o quiz online."
    first.blocked_students.append("[DESCONHECIDO]")
    first.micro_adaptations[0].concrete_instruction = "Distribua tablets."
    second.micro_adaptations[0].required_resources = ["internet"]
    plan.page_by_page_plan.pop()
    assert len(validate_output(plan, ctx, pages, targets)) >= 8

    fixed, removed = enforce(plan, ctx, pages, targets)
    assert not validate_output(fixed, ctx, pages, targets)
    assert {v.action for v in removed} == {"rejected"}
    assert {"TIME_BUDGET", "NO_INDIVIDUAL_DEVICES", "UNAVAILABLE_RESOURCE", "PAGE_COVERAGE"} <= {
        v.rule_id for v in removed
    }
    assert first.micro_adaptations[0].id in {v.adaptation_id for v in removed}
    assert len(fixed.page_by_page_plan) == 6 and fixed.plan_total_minutes == 50
    assert "tablet" not in decision_text(fixed.model_dump(mode="json"))
    assert len(fixed.rejected_utopian_ideas) > len(plan.rejected_utopian_ideas)
    # A entrada não é alterada: o plano original continua com as violações.
    assert validate_output(plan, ctx, pages, targets)


def test_stubborn_violation_is_removed_not_published(client, monkeypatch):
    original = mock_agents.judge

    def stubborn(payload):
        plan = original(payload)
        action = plan.page_by_page_plan[2].micro_adaptations[0]
        action.action_title = "Vídeo no YouTube para cada tablet"
        return plan

    monkeypatch.setattr(mock_agents, "judge", stubborn)
    body = completed(client, client.post("/api/simulations/run", json=PRESET_RUN).json())
    plan = body["judge_output"]
    assert "ma_3_1" not in {a["id"] for a in adaptations(plan)}
    actions = {(v["adaptation_id"], v["action"]) for v in plan["constraint_violations"]}
    assert ("ma_3_1", "repaired") in actions and ("ma_3_1", "rejected") in actions
    assert any("removida" in idea for idea in plan["rejected_utopian_ideas"])
    assert "youtube" not in decision_text(plan)


def test_agent_events_carry_risk_and_latency(client):
    job = client.post("/api/simulations/run", json=PRESET_RUN).json()
    events = [e for e in consume(client, job) if e.type.value == "AGENT_COMPLETED"]
    assert {e.agent for e in events} == {
        "class", "student:stu_tea", "student:stu_dislexia", "student:stu_defasagem"
    }
    for event in events:
        assert event.payload["risk"] in {"HIGH", "MEDIUM", "LOW"}
        assert event.payload["latency_ms"] >= 0
        assert ("ALUNO_" in event.message) == event.agent.startswith("student:")


def test_parallel_agents_take_the_slowest_not_the_sum(tmp_path):
    from app.config import Settings
    from app.main import create_app
    from fastapi.testclient import TestClient

    app = create_app(Settings(database_path=tmp_path / "parallel.sqlite", mock_latency_ms=250))
    with TestClient(app) as client:
        created = client.post(
            "/api/students",
            data={
                "classroom_id": "cls_restrita",
                "cognitive_profile": "TDAH combinado",
                "teacher_observations": "Perde o foco após 4 linhas de texto sem pausa.",
                "sensory_triggers": json.dumps(["ruído de fundo"]),
                "reviewed": "true",
            },
        )
        assert created.status_code == 201
        run = PRESET_RUN | {
            "student_ids": PRESET_RUN["student_ids"] + [created.json()["student"]["id"]]
        }
        body = completed(client, client.post("/api/simulations/run", json=run).json())
    feedback = body["parallel_feedback"]
    latencies = [feedback["class"]["latency_ms"]] + [s["latency_ms"] for s in feedback["students"]]
    assert len(latencies) == 5 and min(latencies) >= 140
    elapsed = body["telemetry"]["parallel_roleplay_ms"]
    assert elapsed <= 1.5 * max(latencies), (elapsed, latencies)
    assert elapsed < 0.6 * sum(latencies)
    assert body["telemetry"]["judge_ms"] >= 150
