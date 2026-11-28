from typing import Literal

from pydantic import Field

from .base import BaseModel


class LessonPage(BaseModel):
    page_index: int = Field(ge=1)
    title_guess: str
    sanitized_text: str
    word_count: int
    has_dense_text: bool  # word_count > 90
    has_exercises: bool
    has_images: bool = False
    extraction_method: Literal["pymupdf", "pdfplumber", "ocr", "manual"]
    text_quality: Literal["GOOD", "PARTIAL", "POOR"]
    content_hash: str  # SHA-256 do texto sanitizado


class LessonDocument(BaseModel):
    schema_version: str = "1.0"
    id: str
    filename: str
    total_pages: int
    pages: list[LessonPage]
    anonymization_audit_id: str | None = None
    created_at: str
