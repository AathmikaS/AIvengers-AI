"""Interview question generation and answer evaluation tests."""

from types import SimpleNamespace

import pytest
import httpx
from pydantic import ValidationError

from backend.main import app
from backend.routers import interviews
from backend.schemas.interview import InterviewEvaluationRequest
from backend.services import interview_service
from backend.services.interview_service import evaluate_interview_answer, get_interview_questions


def test_questions_include_all_categories_for_selected_role() -> None:
    response = get_interview_questions("data-analyst")

    assert response.career_title == "Data Analyst"
    assert {item.category for item in response.questions} == {"technical", "behavioral", "situational"}
    assert all("Data Analyst" in item.question for item in response.questions)


def test_empty_answer_is_rejected() -> None:
    with pytest.raises(ValidationError):
        InterviewEvaluationRequest(career_id="data-analyst", question_id="data-analyst:technical", answer="  ")


def test_valid_answer_has_bounded_transparent_scores_and_feedback() -> None:
    question = get_interview_questions("data-analyst").questions[0]
    result = evaluate_interview_answer(
        "data-analyst",
        question.question_id,
        "I would use SQL and Python to combine the data, then test the result against a sample and explain the tradeoff.",
    )

    assert result.answer_mode == "local_fallback"
    assert result.scores.relevance in range(1, 6)
    assert result.scores.technical_correctness in range(1, 6)
    assert set(result.rationale) == {"relevance", "technical_correctness", "clarity", "completeness"}
    assert result.strengths and result.improvement_areas
    assert "[Context/problem]" in result.stronger_answer_example
    assert "not objective" in result.feedback_note


def test_gemini_failure_returns_deterministic_local_evaluation(monkeypatch) -> None:
    question = get_interview_questions("software-engineer").questions[0]
    monkeypatch.setattr(
        interview_service,
        "settings",
        SimpleNamespace(
            gemini_enabled=True,
            interview_external_processing_allowed=True,
            gemini_api_key="test-key",
            gemini_model="test-model",
        ),
    )

    result = evaluate_interview_answer(
        "software-engineer",
        question.question_id,
        "I would use Python and Java, then test the implementation with examples and review the results.",
        allow_external_processing=True,
        gemini_evaluator=lambda *_: (_ for _ in ()).throw(RuntimeError("provider unavailable")),
    )
    expected = evaluate_interview_answer(
        "software-engineer",
        question.question_id,
        "I would use Python and Java, then test the implementation with examples and review the results.",
    )

    assert result.answer_mode == "local_fallback"
    assert result.model_dump() == expected.model_dump()


def test_interview_missing_gemini_key_uses_local_feedback(monkeypatch) -> None:
    question = get_interview_questions("data-analyst").questions[0]
    monkeypatch.setattr(
        interview_service,
        "settings",
        SimpleNamespace(
            gemini_enabled=True,
            interview_external_processing_allowed=True,
            gemini_api_key="",
            gemini_model="test-model",
        ),
    )
    calls = []
    result = evaluate_interview_answer(
        "data-analyst",
        question.question_id,
        "I would use SQL to check the data and test the result.",
        allow_external_processing=True,
        gemini_evaluator=lambda *_: calls.append(True),
    )
    assert result.answer_mode == "local_fallback"
    assert calls == []


@pytest.mark.parametrize(
    "failure",
    [RuntimeError("429 quota exceeded"), httpx.ConnectError("provider network unavailable")],
    ids=["quota", "network"],
)
def test_interview_quota_and_network_failures_use_local_feedback(monkeypatch, failure) -> None:
    question = get_interview_questions("data-analyst").questions[0]
    monkeypatch.setattr(
        interview_service,
        "settings",
        SimpleNamespace(
            gemini_enabled=True,
            interview_external_processing_allowed=True,
            gemini_api_key="test-key",
            gemini_model="test-model",
        ),
    )
    result = evaluate_interview_answer(
        "data-analyst",
        question.question_id,
        "I would use SQL to check the data and test the result.",
        allow_external_processing=True,
        gemini_evaluator=lambda *_: (_ for _ in ()).throw(failure),
    )
    assert result.answer_mode == "local_fallback"
    assert result.scores.relevance in range(1, 6)


def test_api_routes_are_registered_and_evaluation_uses_response_schema(monkeypatch) -> None:
    paths = {route.path for route in app.routes if hasattr(route, "path")}
    assert "/interviews/roles" in paths
    assert "/interviews/roles/{career_id}/questions" in paths
    assert "/interviews/evaluate" in paths

    question = get_interview_questions("ai-engineer").questions[1]
    result = interviews.evaluate_answer(
        InterviewEvaluationRequest(
            career_id="ai-engineer",
            question_id=question.question_id,
            answer="I practiced Python with a small project, asked for feedback, and documented what I learned.",
        )
    )
    assert result.answer_mode == "local_fallback"
