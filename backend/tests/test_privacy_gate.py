import pymupdf
from app.db.seed import load_fixture
from app.privacy_gate.alias_registry import SessionAliasRegistry
from app.privacy_gate.anonymizer import scrub, valid_cpf
from hypothesis import given, settings
from hypothesis import strategies as st


def pdf(*pages):
    with pymupdf.open() as doc:
        for text in pages:
            doc.new_page().insert_textbox((35, 30, 555, 790), text, fontsize=11)
        doc.set_metadata({"author": "Secretaria Escola XYZ"})
        return doc.tobytes()


def test_canaries_and_spans():
    groups = load_fixture("pii_canaries.json")
    source = "\n".join(
        v for values in groups.values() if isinstance(values, list) for v in values
    )
    result = scrub(source, SessionAliasRegistry())
    for entity in result.entities_removed:
        a, b = entity.sanitized_span
        assert result.sanitized_text[a:b] == entity.replacement_token
    for values in groups.values():
        if isinstance(values, list):
            assert all(v not in result.model_dump_json() for v in values)


def test_aliases_and_allowlist():
    reg = SessionAliasRegistry()
    result = scrub(
        "Aluno: João Pedro de Souza, CPF 123.456.789-00, Matrícula 2026-441, E.E. Dom Bosco, João errou frações",
        reg,
    )
    assert result.sanitized_text.count("[ALUNO_A]") == 2
    assert "João" not in result.sanitized_text
    assert scrub("João errou Q3", reg).sanitized_text.startswith("[ALUNO_A]")
    allow = "Teorema de Pitágoras e Fórmula de Bhaskara"
    assert scrub(allow, reg).sanitized_text == allow
    assert not valid_cpf("111.111.111-11") and valid_cpf("529.982.247-25")
    assert "[CPF_REMOVIDO]" in scrub("CPF: 111.111.111-11", reg).sanitized_text


def test_masked_preview_and_masked_text():
    groups = load_fixture("pii_canaries.json")
    source = (
        "Aluno: Mariana Costa Lima, CPF 442.118.900-02, "
        "Matrícula 2026-048291, E.E. Dom Bosco"
    )
    result = scrub(source, SessionAliasRegistry())
    person = next(e for e in result.entities_removed if e.entity_type == "PERSON")
    assert person.masked_preview == "Ma*** Co*** Li***"
    assert "Mariana" not in person.masked_preview
    for entity in result.entities_removed:
        if entity.entity_type != "PERSON":
            assert entity.masked_preview == "***"
    assert result.masked_text is not None
    assert "Mariana" not in result.masked_text
    assert "Ma*** Co*** Li***" in result.masked_text
    assert "***" in result.masked_text
    for values in groups.values():
        if isinstance(values, list):
            assert all(v not in result.masked_text for v in values)


@given(st.integers(min_value=100000, max_value=999999))
@settings(max_examples=50)
def test_variants(n):
    raw = [f"2026-{n}", f"pai{n}@exemplo.org", f"(81) 9{n // 100:04d}-{n % 10000:04d}"]
    audit = scrub("Matrícula: " + ", ".join(raw), SessionAliasRegistry())
    assert all(v not in audit.sanitized_text for v in raw)


def test_preview(client, app, caplog, monkeypatch):
    def never(*args):
        raise AssertionError("preview invocou provider")

    monkeypatch.setattr(app.state.provider, "generate", never)
    obs = load_fixture("presets.json")["demo_live_input"]["teacher_observations"]
    response = client.post(
        "/api/students/preview-privacy",
        data={"teacher_observations": obs},
        files={
            "exam_file": (
                "prova_joao_silva.pdf",
                pdf("Aluno: Mariana Costa Lima\nQ3 em branco"),
            )
        },
    )
    assert response.status_code == 200
    page = response.json()["exam_preview"]["pages"][0]
    exam_text = page["sanitized_text"]
    assert "[ALUNO_D]" in exam_text and "Q3 em branco" in exam_text
    assert page["entity_counts"].get("PERSON", 0) >= 1
    assert page["entities_removed"]
    assert all(
        "***" in entity["masked_preview"] for entity in page["entities_removed"]
    )
    audit = response.json()["privacy"]
    assert "[ALUNO_D]" in audit["sanitized_text"] and audit["requires_human_review"]
    assert audit["masked_text"] is not None
    for value in (
        "Mariana Costa Lima",
        "Secretaria Escola XYZ",
        "prova_joao_silva.pdf",
    ):
        assert value not in response.text + caplog.text
    for values in load_fixture("pii_canaries.json").values():
        if isinstance(values, list):
            assert all(v not in response.text for v in values)
    image = client.post(
        "/api/students/preview-privacy",
        files={"exam_file": ("f.png", b"\x89PNG\r\n\x1a\n")},
    )
    assert image.json()["exam_preview"]["pages"][0]["text_quality"] == "POOR"


def test_first_name_followed_by_full_name():
    registry = SessionAliasRegistry(start=3)
    assert scrub("Aluno: Lucas", registry).sanitized_text == "Aluno: [ALUNO_D]"
    assert scrub("Aluno: Lucas Gabriel Almeida", registry).sanitized_text == "Aluno: [ALUNO_D]"
    assert scrub("Lucas precisa de apoio.", registry).sanitized_text == "[ALUNO_D] precisa de apoio."
    assert scrub("Aluno: Lucas Ramos", registry).sanitized_text == "Aluno: [ALUNO_E]"
    assert scrub("Lucas falou.", registry).sanitized_text == "[PESSOA] falou."


def test_peer_with_same_first_name_in_student_import(client):
    observation = "Estuda com o colega Lucas, identificado como Aluno: Lucas"
    fields = {"teacher_observations": observation}
    files = {"exam_file": ("prova.pdf", pdf("Aluno: Lucas Gabriel Almeida\nQ1: x = 5. Correto."))}
    preview = client.post("/api/students/preview-privacy", data=fields, files=files)
    assert preview.status_code == 200
    result = preview.json()
    assert result["privacy"]["sanitized_text"].count("[ALUNO_E]") == 2
    assert result["exam_preview"]["pages"][0]["sanitized_text"].startswith("Aluno: [ALUNO_D]")
    saved = client.post("/api/students", files=files, data=fields | {
        "classroom_id": "cls_restrita", "cognitive_profile": "Teste", "reviewed": True
    })
    assert saved.status_code == 201
    student = saved.json()["student"]
    assert student["pseudonym"] == "[ALUNO_D]"
    assert student["teacher_observations"] == result["privacy"]["sanitized_text"]
