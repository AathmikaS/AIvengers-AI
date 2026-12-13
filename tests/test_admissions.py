"""Admission assistant ingestion, retrieval, citation, and fallback tests."""

from pathlib import Path

import httpx
import pytest
import pymupdf
from backend.main import app
from backend.services.admission_rag_service import (
    answer_admission_question,
    ingest_approved_documents,
    load_admission_index,
)


def make_pdf(path: Path, pages: list[str]) -> None:
    document = pymupdf.open()
    for content in pages:
        page = document.new_page()
        page.insert_text((72, 72), content)
    document.save(path)
    document.close()


def make_index(tmp_path: Path):
    documents = tmp_path / "approved"
    documents.mkdir()
    make_pdf(
        documents / "admissions.pdf",
        [
            "Applications for the undergraduate program close on 30 June. Submit the application online.",
            "Applicants must provide a certified transcript and proof of English proficiency.",
        ],
    )
    (documents / "fees.txt").write_text(
        "Tuition fees are published in the annual fee schedule.\nContact admissions for current details.\n",
        encoding="utf-8",
    )
    index_path = tmp_path / "private-index.joblib"
    ingest_approved_documents(documents, index_path)
    return load_admission_index(index_path)


def test_ingestion_preserves_pdf_pages_and_text_lines(tmp_path: Path) -> None:
    index = make_index(tmp_path)
    pdf_chunks = [chunk for chunk in index["chunks"] if chunk["document_name"] == "admissions.pdf"]
    text_chunks = [chunk for chunk in index["chunks"] if chunk["document_name"] == "fees.txt"]

    assert {chunk["page_number"] for chunk in pdf_chunks} == {1, 2}
    assert all(chunk["line_start"] is None for chunk in pdf_chunks)
    assert text_chunks[0]["line_start"] == 1
    assert text_chunks[0]["line_end"] == 2


def test_answerable_question_uses_cited_retrieved_evidence(tmp_path: Path) -> None:
    index = make_index(tmp_path)
    called = []

    def generator(question, evidence):
        called.append((question, evidence))
        return {"answer": "The deadline is 30 June.", "sources": evidence[:1]}

    response = answer_admission_question(
        "When do applications close?",
        index=index,
        generator=generator,
        gemini_enabled=True,
        external_processing_allowed=True,
        api_key="test-key",
        model="test-model",
    )

    assert response.answer_mode == "gemini"
    assert response.verified_from_documents is True
    assert "admissions.pdf, p. 1" in response.answer
    assert response.sources[0].page_number == 1
    assert called and called[0][1][0]["text"].find("30 June") >= 0


def test_unanswerable_question_does_not_call_generator(tmp_path: Path) -> None:
    index = make_index(tmp_path)
    called = False

    def generator(question, evidence):
        nonlocal called
        called = True
        raise AssertionError("must not generate without retrieved evidence")

    response = answer_admission_question(
        "What is the dormitory meal price?",
        index=index,
        generator=generator,
        gemini_enabled=True,
        external_processing_allowed=True,
        api_key="test-key",
        model="test-model",
    )

    assert response.answer_mode == "unverified"
    assert response.verified_from_documents is False
    assert "could not verify" in response.answer.lower()
    assert response.sources == []
    assert called is False


def test_question_with_no_indexed_documents_abstains_without_external_call(monkeypatch) -> None:
    from backend.services import admission_rag_service

    monkeypatch.setattr(admission_rag_service, "load_admission_index", lambda: None)
    response = answer_admission_question("What are the admission fees?")

    assert response.answer_mode == "unverified"
    assert response.verified_from_documents is False
    assert response.sources == []
    assert "could not verify" in response.answer.casefold()


def test_missing_gemini_configuration_returns_local_citations(tmp_path: Path) -> None:
    index = make_index(tmp_path)
    response = answer_admission_question("When do applications close?", index=index)

    assert response.answer_mode == "local_evidence_fallback"
    assert response.verified_from_documents is True
    assert "admissions.pdf, p. 1" in response.answer
    assert response.sources


@pytest.mark.parametrize(
    "failure",
    [RuntimeError("429 quota exceeded"), httpx.ConnectError("provider network unavailable")],
    ids=["quota", "network"],
)
def test_gemini_quota_and_network_failures_return_local_citations(tmp_path: Path, failure: Exception) -> None:
    index = make_index(tmp_path)

    def failing_generator(question, evidence):
        raise failure

    response = answer_admission_question(
        "When do applications close?",
        index=index,
        generator=failing_generator,
        gemini_enabled=True,
        external_processing_allowed=True,
        api_key="test-key",
        model="test-model",
    )

    assert response.answer_mode == "local_evidence_fallback"
    assert response.verified_from_documents is True
    assert "admissions.pdf, p. 1" in response.answer
    assert "429 quota exceeded" not in response.answer
    assert "provider network unavailable" not in response.answer


def test_unsupported_generated_number_falls_back_to_cited_evidence(tmp_path: Path) -> None:
    index = make_index(tmp_path)
    response = answer_admission_question(
        "When do applications close?",
        index=index,
        generator=lambda question, evidence: {
            "answer": "Applications close on 31 December.",
            "sources": evidence[:1],
        },
        gemini_enabled=True,
        external_processing_allowed=True,
        api_key="test-key",
        model="test-model",
    )

    assert response.answer_mode == "local_evidence_fallback"
    assert "31 December" not in response.answer
    assert "admissions.pdf, p. 1" in response.answer


def test_api_endpoint_returns_unverified_response_for_unknown_question(monkeypatch) -> None:
    from backend.routers import admissions

    monkeypatch.setattr(
        admissions,
        "answer_admission_question",
        lambda question: {
            "answer": "I could not verify this information in the approved admission documents currently indexed.",
            "answer_mode": "unverified",
            "verified_from_documents": False,
            "sources": [],
            "message": "No admission index is available.",
        },
    )
    route = next(route for route in app.routes if getattr(route, "path", None) == "/admissions/ask")
    result = route.endpoint(admissions.AdmissionQuestion(question="What is the application fee?"))

    assert result["answer_mode"] == "unverified"
    assert result["sources"] == []


def test_malformed_pdf_fails_with_clear_error(tmp_path: Path) -> None:
    documents = tmp_path / "approved"
    documents.mkdir()
    (documents / "broken.pdf").write_bytes(b"not a pdf")

    try:
        ingest_approved_documents(documents, tmp_path / "index.joblib")
    except ValueError as exc:
        assert "Could not read admission PDF" in str(exc)
    else:
        raise AssertionError("Malformed PDF should not be indexed")
