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
