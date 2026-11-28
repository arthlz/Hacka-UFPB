import json

from app.common import digest, now
from app.config import FIXTURES
from app.schemas.classroom import ClassroomContext
from app.schemas.lesson import LessonDocument, LessonPage
from app.schemas.student import StudentProfile


def load_fixture(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def lesson_page(index, text, method="manual", has_images=False):
    words = len(text.split())
    return LessonPage(
        page_index=index,
        title_guess=text.partition("\n")[0][:80],
        sanitized_text=text,
        word_count=words,
        has_dense_text=words > 90,
        has_exercises=any(
            x in text.lower() for x in ("resolva", "exercício", "1)", "problema")
        ),
        has_images=has_images,
        extraction_method=method,
        text_quality="GOOD"
        if len(text.strip()) >= 30
        else "PARTIAL"
        if words
        else "POOR",
        content_hash=digest(text),
    )


def preset_models():
    raw = load_fixture("presets.json")
    pages = [
        lesson_page(i, t) for i, t in enumerate(load_fixture("lesson_pages.json"), 1)
    ]
    return {
        "classrooms": [ClassroomContext.model_validate(x) for x in raw["classrooms"]],
        "students": [StudentProfile.model_validate(x) for x in raw["students"]],
        "lessons": [
            LessonDocument(
                id="les_demo_mat",
                filename="aula_demo.pdf",
                total_pages=len(pages),
                pages=pages,
                created_at=now(),
            )
        ],
    }


async def seed(db):
    async with db.connection() as conn:
        for table, models in preset_models().items():
            await conn.executemany(
                f"INSERT OR IGNORE INTO {table}(id,body) VALUES (?,?)",
                [(m.id, m.model_dump_json()) for m in models],
            )
