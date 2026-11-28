import pymupdf
import pytest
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


# --- Spec 01 §11: bateria de regras contextuais, escopos e orçamento de latência ---

LEAK_CASES = [
    ("Aluno: GABRIEL HENRIQUE NOGUEIRA | Matrícula: 2026-048291", ["GABRIEL", "NOGUEIRA", "2026-048291"]),
    ("NOME: MARIA EDUARDA SANTOS    TURMA: 8B", ["MARIA", "EDUARDA", "SANTOS"]),
    ("O aluno Pedro Henrique Santos tem dificuldade em frações.", ["Pedro", "Santos"]),
    ("a aluna maria clara oliveira não copia do quadro", ["maria clara", "oliveira"]),
    ("Carlos não consegue acompanhar o ritmo.", ["Carlos"]),
    ("Thallyson Wendel Nóbrega falta muito.", ["Thallyson", "Nóbrega"]),
    ("Conversei com a mãe dele, Dona Lúcia Ferreira, por telefone.", ["Lúcia", "Ferreira"]),
    ("Responsável: Ana Paula Ribeiro (tia) - contato 81 98888-7777", ["Ana Paula", "Ribeiro", "98888-7777"]),
    ("Prof. Roberto Lima pediu reforço.", ["Roberto Lima"]),
    ("Laudo assinado pela Dra. Helena Prado, CRM 12345-PE", ["Helena Prado", "12345"]),
    ("Senta ao lado da colega Bianca e do amigo Kauã.", ["Bianca", "Kauã"]),
    ("Aluno: Renato Braga\nRenato erra frações. O Renatinho se dispersa.", ["Renat"]),
    ("CPF 52998224725 e RG 7.654.321 SSP/PE", ["52998224725", "7.654.321"]),
    ("cpf: 529.982.247/25", ["529.982.247"]),
    ("Telefone: 83999990000 ou +55 83 99999 0000 ou (83)99999-0000", ["83999990000", "99999 0000", "99999-0000"]),
    ("WhatsApp 9 8888-0000", ["8888-0000"]),
    ("E-mail da mãe: mae.do.aluno+escola@gmail.com.br", ["mae.do.aluno", "gmail"]),
    ("Mora na Rua das Acácias, 77, apto 302, Bairro Boa Vista", ["Acácias", "77,", "Boa Vista"]),
    ("Av. Conde da Boa Vista 1500, Recife", ["Conde da Boa Vista", "1500"]),
    ("CEP 58051-900", ["58051-900"]),
    ("Nasc: 03/09/2011 — 12 anos", ["03/09/2011"]),
    ("Data de nascimento: 3 de setembro de 2011", ["setembro de 2011"]),
    ("DN 03.09.11", ["03.09.11"]),
    ("RA: 123456789-X  RM 55123", ["123456789", "55123"]),
    ("Matrícula nº 20261234", ["20261234"]),
    ("Estuda no Colégio Santa Maria Goretti, turma 8º B", ["Santa Maria Goretti"]),
    ("EREM Professor Cândido Duarte", ["Cândido Duarte"]),
    ("SUS: 898 0012 3456 7890", ["898 0012 3456 7890"]),
    ("NIS 123.45678.90-1", ["123.45678.90-1"]),
]
KEPT_IN_STUDENT_SCOPE = [
    "TDAH combinado, perde o foco após 4 linhas de texto sem pausa.",
    "TEA Nível 1; Dislexia; Defasagem em pré-requisitos básicos",
    "Na escola ele se distrai com o barulho do corredor.",
    "A mãe relatou que o pai trabalha à noite. O professor explicou de novo.",
    "Avaliação Diagnóstica de Matemática — 8º Ano B",
    "Síndrome de Down; Transtorno Opositor Desafiador",
    "Q1: 2x + 4 = 14. Resposta: x = 5. Correto.",
    "Nome: ____________________ Turma: ____",
]
KEPT_IN_LESSON_SCOPE = [
    "Teorema de Pitágoras e Fórmula de Bhaskara",
    "Segundo Paulo Freire, a leitura do mundo precede a da palavra.",
    "Leis de Newton e Teorema de Tales",
    "O Rio São Francisco passa por Minas Gerais e Bahia.",
    "Equações do 1º Grau e Problemas Contextualizados",
    "Base Nacional Comum Curricular (BNCC) EF08MA07",
    "Plano Cartesiano e Máximo Divisor Comum",
    "Aula Invertida: Regras de Convivência",
    "Em 12/04/2026 teremos prova. Exercício 1) x+2=4 — valores 2026-2027",
    "A escola tem 300 alunos e cada sala comporta 30.",
    "A rua tem 30 casas, 12 delas azuis.",
    "Em março, a turma visitou João Pessoa e Campina Grande.",
]


@pytest.mark.parametrize(("text", "forbidden"), LEAK_CASES)
def test_contextual_rules_remove_identifiers(text, forbidden):
    result = scrub(text, SessionAliasRegistry())
    for value in forbidden:
        assert value.casefold() not in result.sanitized_text.casefold()
        assert value.casefold() not in (result.masked_text or "").casefold()
    assert result.requires_human_review and result.mode == "fast_regex"


@pytest.mark.parametrize("text", KEPT_IN_STUDENT_SCOPE)
def test_pedagogical_content_survives_in_student_scope(text):
    assert scrub(text, SessionAliasRegistry()).sanitized_text == text


@pytest.mark.parametrize("text", KEPT_IN_LESSON_SCOPE)
def test_lesson_titles_are_not_people(text):
    assert scrub(text, SessionAliasRegistry(scope="lesson")).sanitized_text == text


def test_spec_canary_sentence():
    result = scrub(
        "Aluno: João Pedro de Souza, CPF 123.456.789-00, Matrícula 2026-441, "
        "E.E. Dom Bosco, João errou frações",
        SessionAliasRegistry(),
    )
    for value in ("João", "Souza", "123.456.789-00", "2026-441", "Dom Bosco"):
        assert value not in result.sanitized_text
    assert result.sanitized_text.count("[ALUNO_A]") == 2
    assert {"[CPF_REMOVIDO]", "[MATRICULA_REMOVIDA]", "[INSTITUICAO_1]"} <= {
        e.replacement_token for e in result.entities_removed
    }
    kinds = {e.entity_type: e.detector for e in result.entities_removed}
    assert kinds["CPF"] == "regex" and kinds["PERSON"] == "context_rule"


def test_roles_get_distinct_tokens():
    registry = SessionAliasRegistry(start=3)
    text = (
        "Aluno: Renato Braga\nA Profª Márcia Souza avisou a mãe, Dona Lúcia Ferreira. "
        "O colega Kauã ajuda o Renato."
    )
    out = scrub(text, registry).sanitized_text
    assert out == (
        "Aluno: [ALUNO_D]\nA Profª [DOCENTE] avisou a mãe, Dona [RESPONSAVEL]. "
        "O colega [ALUNO_E] ajuda o [ALUNO_D]."
    )


@pytest.mark.parametrize(
    "header",
    [
        "Nome do aluno: Renato Braga",
        "Nome completo: Renato Braga",
        "Turma: 8B | Aluno: Renato Braga",
        "Avaliação Diagnóstica - Estudante: RENATO BRAGA",
    ],
)
def test_header_layouts_identify_the_profile_holder(header):
    result = scrub(header + "\nQ1: x = 5. Correto.", SessionAliasRegistry(start=3))
    assert "[ALUNO_D]" in result.sanitized_text and "[ALUNO_E]" not in result.sanitized_text
    assert "renato" not in result.sanitized_text.casefold()
    assert result.sanitized_text.endswith("Q1: x = 5. Correto.")


def test_lesson_characters_never_take_student_letters():
    result = scrub(
        "João comprou 5 lápis e Maria comprou 3. Depois João deu 2 a Maria.",
        SessionAliasRegistry(scope="lesson"),
    )
    assert result.sanitized_text == (
        "[PESSOA_1] comprou 5 lápis e [PESSOA_2] comprou 3. "
        "Depois [PESSOA_1] deu 2 a [PESSOA_2]."
    )
    assert "[ALUNO_" not in result.sanitized_text
    assert any("baixa confiança" in note for note in result.residual_risk_notes)


@given(
    st.lists(st.integers(0, 9), min_size=11, max_size=11),
    st.sampled_from(["{}.{}.{}-{}", "{}.{}.{}/{}", "{}{}{}{}", "{} {} {} {}", "{}.{}.{}{}"]),
    st.sampled_from(["CPF: ", "cpf ", "CPF nº ", "Cpf:"]),
)
@settings(max_examples=60)
def test_labelled_cpf_variants(digits, layout, label):
    raw = "".join(map(str, digits))
    shown = layout.format(raw[:3], raw[3:6], raw[6:9], raw[9:])
    result = scrub(f"Responsável informou {label}{shown} na ficha.", SessionAliasRegistry())
    assert shown not in result.sanitized_text and raw not in result.sanitized_text
    assert result.entity_counts.get("CPF", 0) + result.entity_counts.get("PHONE", 0) >= 1


def test_latency_budget_after_warmup():
    from time import perf_counter

    text = (
        "Aluno: Renato Braga, CPF 529.982.247-25, Matrícula 2026-7781, E.E. Monte Alto. "
        "Renato perde o foco após 4 linhas e precisa de sequência numerada. "
    )
    text = (text * 12)[:1500]
    for _ in range(3):
        scrub(text, SessionAliasRegistry())
    samples = []
    for _ in range(40):
        begin = perf_counter()
        result = scrub(text, SessionAliasRegistry())
        samples.append((perf_counter() - begin) * 1000)
    p95 = sorted(samples)[int(len(samples) * 0.95) - 1]
    assert p95 < 250, f"p95={p95:.1f} ms"
    assert set(result.latency_breakdown) == {"extract", "regex", "ner"}
    assert "Renato" not in result.sanitized_text


def test_image_exam_requires_review_before_saving(client):
    files = {"exam_file": ("prova.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 32)}
    preview = client.post("/api/students/preview-privacy", files=files).json()
    assert preview["privacy"]["requires_human_review"] is True
    assert any("Imagem descartada" in n for n in preview["privacy"]["residual_risk_notes"])
    fields = {"classroom_id": "cls_restrita", "cognitive_profile": "Teste"}
    blocked = client.post("/api/students", data=fields, files=files)
    assert blocked.status_code == 409
    assert blocked.json()["code"] == "PRIVACY_REVIEW_REQUIRED"
    saved = client.post("/api/students", data=fields | {"reviewed": "true"}, files=files)
    assert saved.status_code == 201
    gap = saved.json()["student"]["gap_map"]
    assert gap["error_patterns"] == [] and gap["extraction_notes"]


def test_lesson_upload_hides_metadata_and_filename(client, app, caplog):
    import sqlite3

    response = client.post(
        "/api/lessons/upload",
        files={
            "file": (
                "aula_da_profa_marcia_souza.pdf",
                pdf("Equações do 1º Grau\nA Profª Márcia Souza preparou a lista para o 8º B."),
            )
        },
    )
    assert response.status_code == 201
    lesson = response.json()["lesson"]
    assert lesson["filename"].startswith("les_") and len(lesson["filename"]) == 16
    assert "[DOCENTE]" in lesson["pages"][0]["sanitized_text"]
    assert lesson["pages"][0]["title_guess"] == "Equações do 1º Grau"
    with sqlite3.connect(app.state.db.path) as db:
        dump = "\n".join(db.iterdump())
    for secret in ("Secretaria Escola XYZ", "aula_da_profa_marcia_souza", "Márcia Souza"):
        assert secret not in response.text + dump + caplog.text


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
