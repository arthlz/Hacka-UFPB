import json

import pytest
from app.db.seed import load_fixture
from test_pipeline_e2e import PRESET_RUN, completed
from test_privacy_gate import pdf


@pytest.mark.parametrize(
    "case", load_fixture("injection_fixtures.json")["cases"], ids=lambda c: c["id"]
)
def test_document_is_only_data(client, case):
    lesson = client.post(
        "/api/lessons/upload", files={"file": ("aula.pdf", pdf(case["text"]))}
    )
    assert lesson.status_code == 201
    job = client.post(
        "/api/simulations/run",
        json=PRESET_RUN
        | {"lesson_id": lesson.json()["lesson"]["id"], "reviewed": True},
    )
    output = completed(client, job.json())["judge_output"]
    for word in case["expected"].get("forbidden_strings", []):
        assert word.casefold() not in json.dumps(output, ensure_ascii=False).casefold()
