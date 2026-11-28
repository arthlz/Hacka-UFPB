import io
import json
import sqlite3
import wave

import pytest
from app.agents.post_lesson import mentioned
from app.api.post_lesson import NarrativeRegistry
from app.common import ApiProblem
from app.config import Settings
from app.db.seed import load_fixture
from app.main import create_app
from app.privacy_gate import audio
from app.privacy_gate.alias_registry import SessionAliasRegistry
from app.privacy_gate.anonymizer import scrub
from app.privacy_gate.audio import Speech, WhisperTranscriber, check_audio
from fastapi.testclient import TestClient
from test_persistence import canaries, run
from test_pipeline_e2e import PRESET_RUN

OGG = b"OggS" + bytes(64)
RAW = load_fixture("presets.json")["demo_live_input"]["teacher_observations"]
SPOKEN = RAW + " O aluno C terminou a página 4 com ajuda. A aluna B leu em dupla."


class FakeTranscriber:
    """Ocupa o lugar do Whisper: os testes não baixam modelo nem usam rede."""

    name, available = "whisper:teste", True

    def __init__(self, text):
        self.text, self.heard = text, 0

    def transcribe(self, data):
        check_audio(data)
        self.heard += 1
        return Speech(self.text, 41.26, "pt", self.name)


def targeted(body, pseudonym):
    """Primeira microadaptação do plano dirigida a um estudante, e não à turma."""
    return next(
        a
        for p in body["judge_output"]["page_by_page_plan"]
        for a in p["micro_adaptations"]
        if pseudonym in a["target_pseudonyms"]
    )


def test_spoken_account_becomes_pei_updates(tmp_path, caplog):
    settings = Settings(database_path=tmp_path / "aula.sqlite")
    app = create_app(settings)
    app.state.transcriber = FakeTranscriber(SPOKEN)
    payloads, responses = [], []
    generate = app.state.provider.generate

    async def capture(schema, payload, factory):
        payloads.append(payload)
        return await generate(schema, payload, factory)

    app.state.provider.generate = capture
    with TestClient(app) as client:
        body = run(client)
        url = f"/api/simulations/{body['id']}/post-lesson"
        heard = client.post(url + "/preview", files={"audio_file": ("fala.ogg", OGG)})
        responses.append(heard.text)
        assert heard.status_code == 200, heard.text
        heard = heard.json()
        assert heard["account_source"] == "AUDIO"
        assert heard["transcript"] == {
            "duration_s": 41.3,
            "language": "pt",
            "transcriber": "whisper:teste",
        }
        account = heard["privacy"]["sanitized_text"]
        # Quem o relato cita pelo nome vira pessoa sem vínculo, nunca um pseudônimo de perfil.
        assert "[PESSOA_1]" in account and "[CPF_REMOVIDO]" in account
        assert "[ALUNO_" not in account and "aluno C" in account
        assert heard["unlinked_mentions"] == ["[PESSOA_1]"]

        kept, skipped = targeted(body, "[ALUNO_C]"), targeted(body, "[ALUNO_B]")
        form = {
            "account": account,
            "account_source": "AUDIO",
            "transcript": heard["transcript"],
            "actual_duration_minutes": 55,
            "not_covered_pages": [6],
            "unforeseen": "A página 6 ficou para a próxima aula.",
            "adaptations": [
                {"adaptation_id": kept["id"], "applied": True, "worked": "YES"},
                {"adaptation_id": skipped["id"], "applied": False},
            ],
            "participation": [
                {
                    "student_id": "stu_defasagem",
                    "participated": "YES",
                    "completed_activity": "YES",
                    "needed_support": True,
                },
                {"student_id": "stu_tea", "attended": False},
            ],
        }
        unreviewed = client.post(url, json=form)
        assert unreviewed.status_code == 409
        assert unreviewed.json()["code"] == "PRIVACY_REVIEW_REQUIRED"
        created = client.post(url, json=form | {"reviewed": True})
        responses.append(created.text)
        assert created.status_code == 201, created.text
        assert created.json()["pei_generation"] == {
            "status": "ok",
            "is_fallback": False,
        }
        record = created.json()["record"]
        assert record["applied_any_adaptation"] and record["account"] == account
        assert [p["pseudonym"] for p in record["participation"]] == [
            "[ALUNO_C]",
            "[ALUNO_A]",
        ]
        found = {
            (s["pseudonym"], s["basis"][0]["kind"], s["autonomy"]): s
            for s in record["pei_suggestions"]
        }
        assert all(s["status"] == "PENDING" for s in found.values())
        support = found["[ALUNO_C]", "PARTICIPATION", "WITH_SUPPORT"]
        absent = found["[ALUNO_A]", "PARTICIPATION", "TO_VERIFY"]
        worked = found["[ALUNO_C]", "ADAPTATION", None]
        assert worked["basis"][0]["adaptation_id"] == kept["id"]
        assert kept["action_title"] in worked["text"] and "funcionou" in worked["text"]
        untried = found["[ALUNO_B]", "ADAPTATION", None]
        assert "a experimentar" in untried["text"]
        cited = found["[ALUNO_C]", "ACCOUNT", None]
        assert "aluno C terminou a página 4" in cited["basis"][0]["excerpt"]
        # O texto da sugestão não reescreve o relato do professor.
        assert "página 4 com ajuda" not in cited["text"]

        decide = "/api/pei-suggestions/{}/decision"
        approved = client.post(
            decide.format(support["id"]), json={"decision": "APPROVED"}
        )
        assert approved.json()["status"] == "APPROVED" and approved.json()["decided_at"]
        rejected = client.post(
            decide.format(worked["id"]), json={"decision": "REJECTED"}
        )
        assert rejected.json()["status"] == "REJECTED"
        again = client.post(decide.format(support["id"]), json={"decision": "REJECTED"})
        assert again.status_code == 409
        pei = client.get("/api/students/stu_defasagem/pei-updates").json()
        assert [u["id"] for u in pei["items"]] == [support["id"]]
        assert client.get("/api/students/stu_tea/pei-updates").json()["total"] == 0
        assert absent["status"] == "PENDING"
        metrics = client.get("/metrics").json()
        assert "post_lesson_total{applied_adaptation=true}" in json.dumps(metrics)

    # Reinício no mesmo banco: o registro e o PEI aprovado continuam lá.
    with TestClient(create_app(settings)) as client:
        reopened = client.get(url).json()
        statuses = {s["id"]: s["status"] for s in reopened["pei_suggestions"]}
        assert statuses[support["id"]] == "APPROVED"
        assert statuses[worked["id"]] == "REJECTED"
        assert reopened["account"] == account
        responses.append(json.dumps(reopened, ensure_ascii=False))
        pei = client.get("/api/students/stu_defasagem/pei-updates").json()
        assert [u["id"] for u in pei["items"]] == [support["id"]]

    with sqlite3.connect(settings.database_path) as db:
        dump = "\n".join(db.iterdump())
        with pytest.raises(sqlite3.IntegrityError):
            db.execute(
                "UPDATE pei_suggestions SET status='PENDING' WHERE id=?",
                (support["id"],),
            )
    # Nem o áudio nem a transcrição crua chegam ao banco, ao agente, às respostas ou aos logs.
    sinks = "\n".join(responses) + json.dumps(payloads, ensure_ascii=False) + dump
    sinks = (sinks + caplog.text).casefold()
    assert all(canary.casefold() not in sinks for canary in canaries())
    assert "oggs" not in dump.casefold()
    post_lesson = [p for p in payloads if "record" in p]
    assert len(post_lesson) == 1 and post_lesson[0]["record"]["account"] == account


def test_post_lesson_rules(client, app):
    body = run(client)
    url = f"/api/simulations/{body['id']}/post-lesson"
    assert client.get(url).status_code == 404
    typed = client.post(url + "/preview", data={"account": "A aula coube no tempo."})
    assert typed.status_code == 200 and typed.json()["account_source"] == "TEXT"
    assert typed.json()["transcript"] is None
    both = client.post(
        url + "/preview",
        data={"account": "Texto"},
        files={"audio_file": ("fala.ogg", OGG)},
    )
    assert both.status_code == 422
    assert client.post(url + "/preview").status_code == 422
    adaptation = targeted(body, "[ALUNO_C]")["id"]
    for bad in (
        {},
        {"adaptations": [{"adaptation_id": "ma_inexistente", "applied": True}]},
        {"adaptations": [{"adaptation_id": adaptation, "applied": True}] * 2},
        {
            "adaptations": [
                {"adaptation_id": adaptation, "applied": False, "worked": "NO"}
            ]
        },
        {"participation": [{"student_id": "stu_inexistente"}]},
        {"not_covered_pages": [99]},
        {"actual_duration_minutes": 0},
    ):
        assert client.post(url, json=bad).status_code == 422, bad
    # Só campos estruturados: não há texto livre para conferir.
    form = {"adaptations": [{"adaptation_id": adaptation, "applied": True}]}
    key = {"Idempotency-Key": "registro"}
    created = client.post(url, json=form, headers=key)
    assert created.status_code == 201, created.text
    record = created.json()["record"]
    assert record["account"] is None and record["pei_suggestions"] == []
    assert (
        client.post(url, json=form, headers=key).json()["record"]["id"] == record["id"]
    )
    assert client.post(url, json={"actual_duration_minutes": 50}).status_code == 409
    assert client.delete(url).status_code == 200
    assert client.get(url).status_code == 404
    # Depois de removido, a aula aceita outro registro. Texto livre pede revisão.
    note = {"participation": [{"student_id": "stu_tea", "note": "Saiu mais cedo."}]}
    assert client.post(url, json=note).status_code == 409
    again = client.post(url, json=note | {"reviewed": True})
    assert again.status_code == 201 and again.json()["record"]["id"] != record["id"]

    async def fail(*args):
        raise RuntimeError()

    # Sem plano concluído não há o que registrar.
    original, app.state.provider.generate = app.state.provider.generate, fail
    job = client.post("/api/simulations/run", json=PRESET_RUN).json()
    client.get(job["events_url"])
    app.state.provider.generate = original
    failed = f"/api/simulations/{job['simulation_id']}/post-lesson"
    assert client.post(failed, json={"actual_duration_minutes": 50}).status_code == 409
    assert client.delete(f"/api/simulations/{body['id']}").status_code == 200
    assert client.get(url).status_code == 404
    assert client.get("/api/students/stu_inexistente/pei-updates").status_code == 404


def test_agent_failure_keeps_the_teacher_account(client, app, monkeypatch):
    body = run(client)

    async def fail(*args):
        raise RuntimeError()

    monkeypatch.setattr(app.state.provider, "generate", fail)
    form = {"account": "O aluno C pediu mais tempo.", "reviewed": True}
    created = client.post(f"/api/simulations/{body['id']}/post-lesson", json=form)
    assert created.status_code == 201
    assert created.json()["pei_generation"] == {"status": "failed", "is_fallback": True}
    stored = client.get(f"/api/simulations/{body['id']}/post-lesson").json()
    assert stored["account"] == form["account"] and stored["pei_suggestions"] == []


def test_audio_is_checked_before_transcription(client, app, monkeypatch):
    body = run(client)
    url = f"/api/simulations/{body['id']}/post-lesson/preview"
    app.state.transcriber = fake = FakeTranscriber("Fala de teste.")
    for data, status in (
        (b"%PDF-1.7 nada de fala", 415),
        (b"MZ" + bytes(64), 415),
        (b"OggS" + bytes(15 * 1024 * 1024), 413),
    ):
        response = client.post(url, files={"audio_file": ("fala.webm", data)})
        assert response.status_code == status
        assert response.json()["request_id"] == response.headers["x-request-id"]
    assert fake.heard == 0
    for data in (
        b"\x1a\x45\xdf\xa3",
        b"ID3\x03",
        b"RIFF\0\0\0\0WAVE",
        b"\0\0\0\x20ftypM4A ",
    ):
        ok = client.post(url, files={"audio_file": ("fala", data + bytes(32))})
        assert ok.status_code == 200, data
    assert fake.heard == 4
    # Sem o extra de áudio instalado, a API avisa e o relato segue por texto.
    monkeypatch.setattr(WhisperTranscriber, "available", property(lambda self: False))
    app.state.transcriber = WhisperTranscriber()
    missing = client.post(url, files={"audio_file": ("fala.ogg", OGG)})
    assert (missing.status_code, missing.json()["code"]) == (
        503,
        "TRANSCRIBER_UNAVAILABLE",
    )
    assert client.get("/health").json()["checks"]["transcriber"] == "not_installed"
    assert client.post(url, data={"account": "Relato digitado."}).status_code == 200


def test_mentions_need_the_pseudonym_letter():
    text = "A aluna a quem pedi ajuda sentou com o Aluno B. [ALUNO_C] e o estudante AB leram."
    assert mentioned(text) == ["[ALUNO_C]", "[ALUNO_B]", "[ALUNO_AB]"]
    assert mentioned("Os alunos Bem dispostos e a aluna Bia") == []


def test_sanitized_text_can_be_sent_again():
    # O professor recebe o relato pseudonimizado, corrige e reenvia: nada muda de novo.
    header = (
        "Aluno: "
        + load_fixture("pii_canaries.json")["names"][2]
        + ", nasc. 14/05/2012."
    )
    for registry in (NarrativeRegistry, SessionAliasRegistry):
        once = scrub(RAW + " " + header, registry()).sanitized_text
        again = scrub(once, registry())
        assert again.sanitized_text == once and again.entity_counts == {}


def test_decoding_stays_in_memory_and_stops_at_the_limit(monkeypatch):
    pytest.importorskip("av")
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as tone:
        tone.setnchannels(2)
        tone.setsampwidth(2)
        tone.setframerate(8000)
        tone.writeframes(bytes(2 * 2 * 8000))  # 1 s em estéreo a 8 kHz
    samples = audio.decode(buffer.getvalue())
    assert (samples.size, str(samples.dtype)) == (audio.RATE, "float32")
    monkeypatch.setattr(audio, "MAX_SECONDS", 0.5)
    with pytest.raises(ApiProblem) as too_long:
        audio.decode(buffer.getvalue())
    assert too_long.value.status == 413
