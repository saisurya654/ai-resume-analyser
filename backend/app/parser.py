from __future__ import annotations

from io import BytesIO
from pathlib import Path

from docx import Document
from pypdf import PdfReader


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def extract_resume_text(filename: str, content: bytes) -> tuple[str, float]:
    extension = Path(filename).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError("Unsupported file type. Please upload a PDF, DOCX, or TXT file.")

    if extension == ".pdf":
        return _extract_pdf_text(content)
    if extension == ".docx":
        return _extract_docx_text(content)
    return _extract_txt_text(content)


def _extract_pdf_text(content: bytes) -> tuple[str, float]:
    reader = PdfReader(BytesIO(content))
    chunks: list[str] = []
    page_count = max(len(reader.pages), 1)
    extracted_pages = 0

    for page in reader.pages:
        page_text = (page.extract_text() or "").strip()
        if page_text:
            extracted_pages += 1
            chunks.append(page_text)

    text = "\n".join(chunks).strip()
    confidence = round((extracted_pages / page_count) * 100, 2) if text else 0.0
    return text, confidence


def _extract_docx_text(content: bytes) -> tuple[str, float]:
    document = Document(BytesIO(content))
    paragraphs = [paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()]
    text = "\n".join(paragraphs).strip()
    confidence = 98.0 if text else 0.0
    return text, confidence


def _extract_txt_text(content: bytes) -> tuple[str, float]:
    text = content.decode("utf-8", errors="ignore").strip()
    confidence = 99.0 if text else 0.0
    return text, confidence

