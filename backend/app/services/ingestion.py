"""PDF -> page text -> passages -> vectors. Runs in the background after upload."""
import logging

import pymupdf as fitz

from ..config import settings
from ..database import SessionLocal
from ..models import Chunk, Document
from . import embeddings, sarvam_client

log = logging.getLogger(__name__)


def split(text: str, size: int = 1500, overlap: int = 200) -> list[str]:
    """Cut text into passages of about `size` characters, breaking at spaces."""
    text = " ".join(text.split())
    parts, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            space = text.rfind(" ", start + size // 2, end)
            end = space if space != -1 else end
        parts.append(text[start:end])
        if end == len(text):
            break
        start = end - overlap
    return parts


def extract_pages(db, user_id: int, path: str) -> list[str]:
    with fitz.open(path) as pdf:
        if pdf.needs_pass:
            raise ValueError("This PDF is password protected.")
        if pdf.page_count > settings.max_pages:
            raise ValueError(f"PDFs can have at most {settings.max_pages} pages.")
        texts = [page.get_text() for page in pdf]
        # Only pages with pictures and almost no text need paid OCR
        scanned = [i for i, page in enumerate(pdf) if len(texts[i].strip()) < 50 and page.get_images()]
        for start in range(0, len(scanned), 10):
            batch = scanned[start:start + 10]
            with fitz.open() as part:
                for i in batch:
                    part.insert_pdf(pdf, from_page=i, to_page=i)
                data = part.tobytes()
            for i, text in zip(batch, sarvam_client.read_scanned_pdf(db, user_id, data, len(batch))):
                texts[i] = text
    return texts


def process(document_id: int) -> None:
    with SessionLocal() as db:
        doc = db.get(Document, document_id)
        if not doc:
            return
        try:
            pages = extract_pages(db, doc.user_id, doc.path)
            passages = [(number, part) for number, text in enumerate(pages, 1) for part in split(text)]
            if not passages:
                raise ValueError("No readable text was found in this PDF.")
            vectors = embeddings.embed([text for _, text in passages])
            doc.chunks = [Chunk(page=n, text=t, embedding=v) for (n, t), v in zip(passages, vectors)]
            doc.page_count, doc.status = len(pages), "ready"
        except Exception as error:
            log.exception("Processing document %s failed", document_id)
            db.rollback()
            doc = db.get(Document, document_id)
            doc.status = "failed"
            # show expected problems to the user, hide internal ones
            known = isinstance(error, (ValueError, sarvam_client.SarvamError)) or hasattr(error, "status_code")
            doc.error = str(getattr(error, "detail", error)) if known else "Could not process this PDF."
        db.commit()
