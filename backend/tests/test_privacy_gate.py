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
    exam_text = response.json()["exam_preview"]["pages"][0]["sanitized_text"]
    assert "[ALUNO_D]" in exam_text and "Q3 em branco" in exam_text
    audit = response.json()["privacy"]
    assert "[ALUNO_D]" in audit["sanitized_text"] and audit["requires_human_review"]
    for value in (
        "Mariana Costa Lima",
        "Secretaria Escola XYZ",
        "prova_joao_silva.pdf",
    ):
        assert value not in response.text + caplog.text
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


def test_titled_exam_header_uses_profile_alias():
    for separator in ("—", "–", "-"):
        registry = SessionAliasRegistry(start=3)
        assert scrub("Estuda com o colega Lucas", registry).sanitized_text.endswith("[ALUNO_E]")
        for prefix in (f"Prova de matemática {separator} ", f"  {separator} "):
            exam = scrub(prefix + "Aluno: Lucas Gabriel Almeida", registry)
            assert exam.sanitized_text == prefix + "Aluno: [ALUNO_D]"


def test_peer_label_after_dash_in_teacher_observation(client):
    response = client.post("/api/students/preview-privacy", data={
        "teacher_observations": "Identificação do colega – Aluno: Lucas",
    }, files={"exam_file": ("prova.pdf", pdf("Aluno: Lucas Gabriel Almeida"))})
    assert response.status_code == 200
    preview = response.json()
    assert preview["privacy"]["sanitized_text"].endswith("[ALUNO_E]")
    assert preview["exam_preview"]["pages"][0]["sanitized_text"] == "Aluno: [ALUNO_D]"


def test_full_name_reuses_the_known_peer_across_pages():
    registry = SessionAliasRegistry(start=3)
    first_page = scrub("Aluno: Lucas Ramos\nEstuda com o colega Lucas Silva.", registry)
    assert first_page.sanitized_text == "Aluno: [ALUNO_D]\nEstuda com o colega [ALUNO_E]."
    second_page = scrub("Lucas Silva ajudou Lucas Ramos.", registry)
    assert second_page.sanitized_text == "[ALUNO_E] ajudou [ALUNO_D]."


def test_unlabelled_full_name_with_multiple_roles_is_ambiguous():
    registry = SessionAliasRegistry()
    scrub("Aluno: Lucas Ramos\nTrabalha com o colega Lucas Ramos.", registry)
    assert scrub("Lucas Ramos falou.", registry).sanitized_text == "[PESSOA] falou."
