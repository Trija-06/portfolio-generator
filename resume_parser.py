"""Extract text from common resume formats."""

from io import BytesIO
from pathlib import Path


def extract_resume_text(filename: str, file_bytes: bytes) -> str:
    """Return readable text from a TXT, PDF, or DOCX file."""
    extension = Path(filename).suffix.lower()

    if extension == ".txt":
        return file_bytes.decode("utf-8", errors="replace").strip()

    if extension == ".pdf":
        from pypdf import PdfReader

        reader = PdfReader(BytesIO(file_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages).strip()

    if extension == ".docx":
        from docx import Document

        document = Document(BytesIO(file_bytes))
        return "\n".join(paragraph.text for paragraph in document.paragraphs).strip()

    raise ValueError("Unsupported file type. Upload a .txt, .pdf, or .docx file.")
