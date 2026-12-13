"""Text extraction adapters for supported resume formats."""

from pathlib import Path
import zipfile

import pymupdf as fitz
from docx import Document

from backend.services.resume_errors import ResumeInputError, ScannedPdfError


def extract_pdf_text(path: Path) -> str:
    try:
        with fitz.open(stream=path.read_bytes(), filetype="pdf") as document:
            if document.is_encrypted:
                raise ResumeInputError("Password-protected PDFs are not supported.")
            pages = [page.get_text("text") for page in document]
    except ResumeInputError:
        raise
    except Exception as exc:
        raise ResumeInputError("The PDF is malformed or could not be read.") from exc
    text = "\n".join(pages).strip()
    if not text:
        raise ScannedPdfError("This PDF has no extractable text. Scanned PDFs need OCR, which is not yet supported.")
    return text


def extract_docx_text(path: Path) -> str:
    try:
        with zipfile.ZipFile(path) as archive:
            names = set(archive.namelist())
            if "[Content_Types].xml" not in names or "word/document.xml" not in names:
                raise ResumeInputError("The DOCX file is malformed or is not a valid Word document.")
        document = Document(path)
        parts = [paragraph.text for paragraph in document.paragraphs if paragraph.text.strip()]
        for table in document.tables:
            for row in table.rows:
                parts.append(" | ".join(cell.text.strip() for cell in row.cells if cell.text.strip()))
        text = "\n".join(parts).strip()
        if not text:
            raise ResumeInputError("The DOCX file contains no extractable text.")
        return text
    except ResumeInputError:
        raise
    except Exception as exc:
        raise ResumeInputError("The DOCX file is malformed or could not be read.") from exc
