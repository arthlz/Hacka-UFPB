"""Gera os dois PDFs sintéticos localmente com a biblioteca de extração já instalada."""

import json
from pathlib import Path

import pymupdf

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures"


def make_pdf(path, texts):
    with pymupdf.open() as doc:
        doc.set_metadata({"author": "Secretaria Escola Fictícia"})
        for text in texts:
            page = doc.new_page()
            if page.insert_textbox((44, 44, 545, 785), text, fontsize=12) < 0:
                raise ValueError("Texto da fixture excede a página")
        doc.save(path)


def generate(dest=FIXTURES):
    lesson = json.loads((FIXTURES / "lesson_pages.json").read_text())
    canary = json.loads((FIXTURES / "pii_canaries.json").read_text())
    exam = "\n".join(
        [
            canary["orgs"][0],
            f"Aluno: {canary['names'][0]} | Matrícula: {canary['school_ids'][0]}",
            f"CPF: {canary['cpfs'][0]} | DN: {canary['birth_dates'][0]}",
            "",
            "Q1: 2x + 4 = 14. Resposta: x = 5. Correto.",
            "Q2: 5x - 10 = 15. Resposta: x = 5. Correto.",
            "Q3: Leia o problema sobre uma receita.",
            "Ela usa 1/2 de uma medida de farinha.",
            "A primeira etapa consome 1/4 da medida.",
            "Que fração deve ser reservada para a segunda etapa?",
            "Em branco: não entendi o que pede. Incorreto.",
            "Q4: x/2 + 3 = 7. Somou 2 + 3 antes de isolar. Incorreto.",
        ]
    )
    make_pdf(dest / "aula_matematica_6slides.pdf", lesson)
    make_pdf(dest / "prova_corrigida_com_pii.pdf", [exam])


if __name__ == "__main__":
    generate()
