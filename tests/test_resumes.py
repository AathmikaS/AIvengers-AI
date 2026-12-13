"""Resume upload, parsing, analysis, and validation tests."""

from io import BytesIO
from types import SimpleNamespace
import pymupdf as fitz
import pytest
from docx import Document
from fastapi import HTTPException, UploadFile

from backend.main import app
from backend.routers.resumes import analyze_resume
from backend.schemas.resume import ResumeAnalysis
from backend.services.resume_analyzer import analyze_resume_text
from backend.services.resume_document import extract_docx_text, extract_pdf_text
from backend.services.resume_errors import ResumeInputError, ScannedPdfError


PDF_MIME = "application/pdf"
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


def run_immediate(coroutine):
    """Run upload coroutines whose in-memory file reads do not yield to a loop."""
    try:
        coroutine.send(None)
    except StopIteration as result:
        return result.value
    raise AssertionError("In-memory upload unexpectedly required an event loop")


def pdf_bytes(text: str) -> bytes:
    document = fitz.open()
    page = document.new_page()
    if text:
        page.insert_text((72, 72), text)
    data = document.tobytes()
    document.close()
    return data


def docx_bytes(text: str) -> bytes:
    document = Document()
    for line in text.splitlines():
        document.add_paragraph(line)
    output = BytesIO()
    document.save(output)
    return output.getvalue()


class MemoryUpload:
    """Small in-memory upload whose reads do not require a background thread."""

    def __init__(self, content: bytes, filename: str, mime: str):
        self.content = BytesIO(content)
        self.filename = filename
        self.content_type = mime

    async def read(self, size: int = -1) -> bytes:
        return self.content.read(size)


def upload(content: bytes, filename: str, mime: str) -> UploadFile:
    return MemoryUpload(content, filename, mime)  # type: ignore[return-value]


def set_private_storage(monkeypatch, tmp_path):
    from backend.services import resume_storage

    monkeypatch.setattr(
        resume_storage,
        "settings",
        SimpleNamespace(resume_storage_dir=tmp_path, resume_max_upload_bytes=1024 * 1024),
    )


def test_pdf_extraction_and_structured_analysis(monkeypatch, tmp_path) -> None:
    set_private_storage(monkeypatch, tmp_path)
    source = """Name: Taylor Example
taylor@example.com
Skills
Python, SQL, communication
Education
BSc Computer Science, Example University
Experience
Software Intern, Example Co.
Projects
Study Planner built with Python
"""
    result = run_immediate(analyze_resume(upload(pdf_bytes(source), "resume.pdf", PDF_MIME)))

    assert isinstance(result, ResumeAnalysis)
    assert result.candidate_name == "Taylor Example"
    assert result.email == "taylor@example.com"
    assert [skill.name for skill in result.skills] == ["Python", "SQL", "Communication"]
    assert result.skills[0].category == "technical_skills"
    assert result.skills[0].evidence == [
        "Python, SQL, communication",
        "Study Planner built with Python",
    ]
    assert result.education == ["BSc Computer Science, Example University"]
    assert result.experience == ["Software Intern, Example Co."]
    assert result.projects == ["Study Planner built with Python"]
    assert list(tmp_path.iterdir()) == []


def test_docx_extraction_includes_table_text_and_analysis(monkeypatch, tmp_path) -> None:
    set_private_storage(monkeypatch, tmp_path)
    document = Document()
    document.add_paragraph("Education")
    document.add_paragraph("Diploma in Design")
    document.add_paragraph("Skills")
    document.add_paragraph("React and JavaScript")
    table = document.add_table(rows=1, cols=1)
    table.cell(0, 0).text = "Projects"
    output = BytesIO()
    document.save(output)

    saved_text = extract_docx_text(_write_temp(tmp_path, output.getvalue()))
    result = analyze_resume_text(saved_text)
    assert result.education == ["Diploma in Design"]
    assert [skill.name for skill in result.skills] == ["JavaScript", "React"]
    assert "Projects" in saved_text


def _write_temp(directory, content: bytes):
    path = directory / "sample.docx"
    path.write_bytes(content)
    return path


def test_scanned_pdf_returns_clear_ocr_message(monkeypatch, tmp_path) -> None:
    set_private_storage(monkeypatch, tmp_path)
    with pytest.raises(HTTPException) as error:
        run_immediate(analyze_resume(upload(pdf_bytes(""), "scan.pdf", PDF_MIME)))
    assert error.value.status_code == 422
    assert "ocr, which is not yet supported" in error.value.detail.lower()
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(
    "content,filename,mime,message",
    [
        (b"data", "resume.txt", "text/plain", "Unsupported file extension"),
        (b"data", "resume.pdf", "text/plain", "MIME type"),
        (b"", "resume.pdf", PDF_MIME, "empty"),
        (b"not a pdf", "resume.pdf", PDF_MIME, "malformed"),
        (b"not a docx", "resume.docx", DOCX_MIME, "malformed"),
    ],
)
def test_invalid_or_malformed_uploads_are_rejected(
    monkeypatch, tmp_path, content: bytes, filename: str, mime: str, message: str
) -> None:
    set_private_storage(monkeypatch, tmp_path)
    with pytest.raises(HTTPException) as error:
        run_immediate(analyze_resume(upload(content, filename, mime)))
    assert message.lower() in error.value.detail.lower()
    assert list(tmp_path.iterdir()) == []


def test_upload_size_limit_is_enforced_and_file_removed(monkeypatch, tmp_path) -> None:
    set_private_storage(monkeypatch, tmp_path)
    from backend.services import resume_storage

    monkeypatch.setattr(resume_storage.settings, "resume_max_upload_bytes", 10)
    with pytest.raises(HTTPException) as error:
        run_immediate(analyze_resume(upload(pdf_bytes("large"), "resume.pdf", PDF_MIME)))
    assert error.value.status_code == 400
    assert "upload limit" in error.value.detail
    assert list(tmp_path.iterdir()) == []


def test_analyzer_does_not_fill_missing_information() -> None:
    result = analyze_resume_text("Some unstructured words without details")
    assert result.candidate_name is None
    assert result.email is None
    assert result.skills == []
    assert result.education == []
    assert result.experience == []
    assert result.projects == []


def test_resume_endpoint_is_registered() -> None:
    assert "post" in app.openapi()["paths"]["/resumes/analyze"]


def test_empty_pdf_reader_raises_scanned_error(tmp_path) -> None:
    path = tmp_path / "scan.pdf"
    path.write_bytes(pdf_bytes(""))
    with pytest.raises(ScannedPdfError):
        extract_pdf_text(path)
