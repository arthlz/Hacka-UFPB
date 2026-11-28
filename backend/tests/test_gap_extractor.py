import pytest

from app.agents.gap_extractor import gaps


@pytest.mark.parametrize(
    ("correction", "mastered"),
    [("Correto.", True), ("✓", True), ("Incorreto.", False),
     ("Não está correto.", False), ("✗", False), ("", False)],
)
def test_mastery_requires_positive_correction(correction, mastered):
    gap = gaps({"exam_id": "exam_test", "exam_pages": [f"Q1: Resposta: x = 5. {correction}"]})
    assert bool(gap.mastered_skills) == mastered


def test_evidence_contains_correction_in_long_question():
    text = "Q3: " + "Dados para o problema. " * 12 + "Em branco: não entendi o que pede."
    gap = gaps({"exam_id": "exam_test", "exam_pages": [text]})
    ref = gap.error_patterns[0].evidence[0]
    assert ref.question_id == "Q3" and ref.page_index == 1
    assert "Em branco: não entendi o que pede" in ref.excerpt
    assert ref.excerpt in text and len(ref.excerpt) <= 160


@pytest.mark.parametrize("question", ["Q1", "Q2"])
def test_mastery_uses_the_mark_on_the_answer(question):
    text = f"{question}: Não use calculadora. Resposta: x = 5. Correto, 1 ponto."
    assert gaps({"exam_id": "exam_test", "exam_pages": [text]}).mastered_skills

    text = f"{question}: Verifique se x = 5 está correto. Resposta: x = 4. Incorreto."
    assert not gaps({"exam_id": "exam_test", "exam_pages": [text]}).mastered_skills


@pytest.mark.parametrize(
    ("excerpt", "mastered"),
    [
        ("x = 5. Correto ou incorreto?", False),
        ("x = 5. Correto\nou incorreto?", False),
        ("Resposta: x = 5. Correto\nou incorreto?", False),
        ("Resposta: x = 5. Correto\nPágina 2 de 3", True),
        ("Resposta: x = 5. Correto?", False),
        ("Resposta: x = 5 (✓)", True),
        ("Resposta: x = 5 (✗)", False),
        ("Resposta: x = 5. Correção da resposta: Correto.", True),
        ("Resposta: x = 5. Correção da resposta: Não está correto.", False),
        ("Resposta: Em branco | Correção: x = 5. Correto.", False),
        ("Resposta: Em branco | x = 5. Correto.", False),
        ("Resposta: x = 4 | Correção: Resposta: x = 5 ✓", False),
        ("Em branco | Correção da resposta: x = 5 (✓)", False),
        ("Resposta: x = 5 | Correção: Correto.", True),
        ("Resposta: x = 5 | Correção: Incorreto.", False),
        ("Resposta: x = 5,5. Correto.", False),
        ("Resposta: 2x = 10, logo x = 5. Correto.", True),
        ("Resposta: 2x = 10, logo x = 5. Incorreto.", False),
        ("Resposta: x = 5. Correto.\nPágina 1 de 2", True),
        ("Resposta: x = 5 (✓)\nPágina 1 de 2", True),
        ("Exemplo: x = 5. Correto.\nResposta: x = 4. Incorreto.", False),
        ("Resposta: x = 4. Incorreto. Gabarito: x = 5. Correto.", False),
        ("Em branco.\nGabarito: Resposta: x = 5 ✓", False),
        ("Resposta: x = 5 ✓\nNota: 1 ponto", True),
        ("Nota: 1 ponto\nResposta: x = 5 (✓)", True),
        ("Nota: — Resposta: x = 5. Correto.", True),
        ("Nota: em revisão; Resposta: x = 4. Incorreto.", False),
        ("Resposta: x = 4. Incorreto. Nota: 0. Solução do professor: x = 5. Correto.", False),
        ("Resposta: x = 4. Incorreto. Nota: 0\nx = 5. Correto.", False),
        ("x = 4. Incorreto. Nota: 0\nSolução da professora: Resposta: x = 5 ✓", False),
        ("Nota: 1 ponto\nx = 5. Correto.", True),
        ("Pontuação: 0,5/1 ponto. x = 5 (✓)", True),
        ("Nota: 1 ponto\nx = 5. Incorreto.", False),
        ("Nota: 1 ponto", False),
        ("x = 5. Nota: 1 ponto\nCorreto.", False),
        ("Resposta: x = 5\nNota: 1 ponto", False),
    ],
)
def test_grade_must_be_a_complete_annotation(excerpt, mastered):
    gap = gaps({"exam_id": "exam_test", "exam_pages": [f"Q1: {excerpt}"]})
    assert bool(gap.mastered_skills) == mastered


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Q1: Resolva 2x + 4 = 14. Nota: 1 ponto\nx = 5. Correto.", ["Q1"]),
        ("Q2: Resolva 2x = 10. Pontuação: —\nx = 5 (✓)", ["Q2"]),
        ("Q1: Verifique se x = 4 é solução. Nota: 1\nx = 5. Correto.", ["Q1"]),
        ("Q1: Teste primeiro x = 4. Nota: 1 ponto\nx = 5. Correto.", ["Q1"]),
        ("Q2: Resolva 2x = 10. Nota: 0\nx = 5. Incorreto.", []),
        ("Q1: x = 4. Incorreto. Nota: 0\nx = 5. Correto.", []),
        ("Q1: x = 4. Nota: 0\nx = 5. Correto.", []),
        ("Q1: x = 4 porque dividi por dois. Nota: 0\nx = 5. Correto.", []),
        ("Q1: Resolva 2x = 10. Obtive x = 4. Nota: 0\nx = 5. Correto.", []),
        ("Q2: Não consegui isolar a incógnita. Nota: 0\nx = 5. Correto.", []),
        ("Q1: 2x + 4 = 14. Nota: 1 ponto\nx = 5. Correto.", ["Q1"]),
        ("Q1: Resolva\n2x + 4 = 14. Nota: 1 ponto\nx = 5. Correto.", ["Q1"]),
        ("Q1: Resolva a equação:\n2x = 10. Nota: 1 ponto\nx = 5. Correto.", ["Q1"]),
        ("Q1: Resolva 2x = 10 logo x = 4. Nota: 0\nx = 5. Correto.", []),
        ("Q1: Resolva 2x = 10\nlogo x = 4. Nota: 0\nx = 5. Correto.", []),
    ],
)
def test_score_between_prompt_attempt_and_solution(text, expected):
    gap = gaps({"exam_id": "exam_test", "exam_pages": [text]})
    assert gap.mastered_skills == [f"Equação linear direta ({q})" for q in expected]


@pytest.mark.parametrize(
    ("options", "mastered"),
    [
        ("x = 4 | x = 5 ✓ | x = 6", True),
        ("x = 5 ✓ | x = 4", True),
        ("x = 4 | x = 5 | x = 6", False),
        ("x = 4 | x = 5 ✗", False),
    ],
)
def test_only_marked_options_supply_correction(options, mastered):
    gap = gaps({"exam_id": "exam_test", "exam_pages": [f"Q2: {options}"]})
    assert bool(gap.mastered_skills) == mastered


def test_numbered_answer_key_does_not_generate_student_evidence():
    pages = [
        "Q1: Resposta: x = 4. Incorreto. Gabarito: x = 5. Correto.\n"
        "Q2: Resposta: x = 5 ✓\nNota: 1 ponto",
        "GABARITO:\nQ1: Resposta: x = 5. Correto.",
        "Q3: Em branco.\nQ4: Somou 2 + 3.",
    ]
    gap = gaps({"exam_id": "exam_test", "exam_pages": pages})
    assert gap.mastered_skills == ["Equação linear direta (Q2)"]
    assert not gap.error_patterns


def test_inline_answer_key_on_separate_lines_preserves_next_question():
    text = "Q1: x = 4. Incorreto.\nGabarito:\nx = 5. Correto.\nQ2: x = 5. Correto."
    gap = gaps({"exam_id": "exam_test", "exam_pages": [text]})
    assert gap.mastered_skills == ["Equação linear direta (Q2)"]


@pytest.mark.parametrize("page_break", [False, True])
def test_empty_answer_key_field_preserves_unseen_questions(page_break):
    first = "Q1: Resposta: x = 4. Incorreto.\nGabarito:"
    second = "Q2: x = 5. Correto."
    pages = [first, second] if page_break else [first + "\n" + second]
    pages.append("Q3: Em branco.")
    gap = gaps({"exam_id": "exam_test", "exam_pages": pages})
    assert gap.mastered_skills == ["Equação linear direta (Q2)"]
    ref = gap.error_patterns[0].evidence[0]
    assert ref.question_id == "Q3" and ref.page_index == len(pages)


@pytest.mark.parametrize("number, is_new", [("Q3", False), ("Q4", True)])
def test_pending_key_label_survives_page_headers(number, is_new):
    pages = [
        "Q3: Respondeu a todas as etapas.\nGabarito:",
        "Avaliação de matemática",
        f"Turma B – Página 3\n{number}: Em branco. Somou 2 + 3.",
    ]
    gap = gaps({"exam_id": "exam_test", "exam_pages": pages})
    assert [p.evidence[0].question_id for p in gap.error_patterns] == (
        [number] if is_new else []
    )
