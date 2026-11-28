import re
from dataclasses import dataclass

import pymupdf

from app.common import ApiProblem

MAX_BYTES = 15 * 1024 * 1024
MAX_PAGES = 25
ACTIVE = re.compile(
    r"/(?:JavaScript|JS|Launch|OpenAction|AA|AcroForm|EmbeddedFiles|EmbeddedFile|RichMedia|SubmitForm)\b"
)


@dataclass(frozen=True)
class RawPage:
    text: str
    has_images: bool = False


def extract(data, *, allow_image=False):
    if len(data) > MAX_BYTES:
        raise ApiProblem(413, "PAYLOAD_TOO_LARGE", "O limite é 15 MB por arquivo.")
    if allow_image and data.startswith((b"\x89PNG\r\n\x1a\n", b"\xff\xd8\xff")):
        return [RawPage("", True)]
    if not data.startswith(b"%PDF-"):
        raise ApiProblem(
            415, "UNSUPPORTED_MEDIA_TYPE", "Envie um PDF nativo com texto selecionável."
        )
    try:
        with pymupdf.open(stream=data, filetype="pdf") as doc:
            if doc.page_count > MAX_PAGES:
                raise ApiProblem(
                    422, "LESSON_TOO_MANY_PAGES", "Envie um PDF com até 25 páginas."
                )
            if not doc.page_count or doc.needs_pass or doc.xref_length() > 50000:
                raise ValueError
            for xref in range(1, doc.xref_length()):
                if ACTIVE.search(doc.xref_object(xref)):
                    raise ApiProblem(
                        415,
                        "UNSUPPORTED_MEDIA_TYPE",
                        "Exporte um PDF estático sem ações ou anexos.",
                    )
            pages = []
            for page in doc:
                text = page.get_text("text", sort=True).strip()
                if len(text) > 30000:
                    raise ApiProblem(
                        413, "PAYLOAD_TOO_LARGE", "Reduza o texto por página."
                    )
                pages.append(RawPage(text, bool(page.get_images())))
            return pages
    except ApiProblem:
        raise
    except Exception:
        raise ApiProblem(
            422,
            "PRIVACY_GATE_FAILED",
            "Não foi possível ler o PDF. Exporte uma cópia estática.",
        ) from None
