"""Stateless role-specific interview practice with rubric-based local feedback."""

from __future__ import annotations

import json
import re
from typing import Any

from backend.config import settings
from backend.schemas.interview import (
    InterviewEvaluationResponse,
    InterviewQuestion,
    InterviewQuestionsResponse,
    RubricScores,
)
from backend.services.career_catalog import load_careers


SCORE_GUIDE = {
    1: "Little relevant evidence in the answer.",
    2: "Some relevant evidence, with major gaps.",
    3: "Adequate evidence, but important detail is missing.",
    4: "Strong, specific evidence with minor gaps.",
    5: "Clear, specific, well-supported response for this prompt.",
}
WORD_PATTERN = re.compile(r"[a-z0-9+#]+", re.IGNORECASE)
BEHAVIOR_MARKERS = ("situation", "task", "action", "result", "learned", "outcome")
CLARITY_MARKERS = ("because", "therefore", "for example", "first", "then", "finally")


def _find_career(career_id: str, careers: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    for career in careers if careers is not None else load_careers():
        if career["career_id"].casefold() == career_id.casefold():
            return career
    raise ValueError(f"Unknown career role: {career_id}")


def _question_id(career_id: str, suffix: str) -> str:
    return f"{career_id}:{suffix}"


def get_interview_questions(career_id: str) -> InterviewQuestionsResponse:
    """Return a deterministic set of technical, behavioral, and situational prompts."""
    career = _find_career(career_id)
    skills = career["required_skills"][:3]
    focus_label = ", ".join(skills)
    questions = [
        InterviewQuestion(
            question_id=_question_id(career["career_id"], "technical"),
            category="technical",
            question=(
                f"For a {career['title']} role, explain how you would use {focus_label} "
                "to solve a realistic problem, and how you would check your result."
            ),
            focus=skills,
        ),
        InterviewQuestion(
            question_id=_question_id(career["career_id"], "behavioral"),
            category="behavioral",
            question=(
                f"Tell me about a time you learned or applied a skill relevant to {career['title']}. "
                "What was the situation, what did you do, and what was the outcome?"
            ),
            focus=["specific example", "personal contribution", "outcome", *skills[:1]],
        ),
        InterviewQuestion(
            question_id=_question_id(career["career_id"], "situational"),
            category="situational",
            question=(
                f"In a {career['title']} project, a deadline is at risk and the team has found a quality issue. "
                "How would you prioritize the work, communicate the risk, and protect quality?"
            ),
            focus=["prioritization", "communication", "quality", "stakeholder"],
        ),
    ]
    return InterviewQuestionsResponse(
        career_id=career["career_id"], career_title=career["title"], questions=questions
    )


def _focus_matches(answer: str, focus: list[str]) -> list[str]:
    lowered = answer.casefold()
    return [item for item in focus if item.casefold() in lowered]


def _coverage_score(matched: int, total: int) -> int:
    if total <= 0 or matched <= 0:
        return 1
    ratio = matched / total
    return 2 if ratio < 0.34 else 3 if ratio < 0.67 else 4 if ratio < 1 else 5


def _local_evaluation(
    career: dict[str, Any], question: InterviewQuestion, answer: str
) -> InterviewEvaluationResponse:
    lowered = answer.casefold()
    words = WORD_PATTERN.findall(answer)
    matched = _focus_matches(answer, question.focus)
    relevance = _coverage_score(len(matched), len(question.focus))

    if question.category == "technical":
        technical = _coverage_score(len(_focus_matches(answer, career["required_skills"][:3])), len(career["required_skills"][:3]))
        technical_rationale = (
            f"Local keyword evidence: {len(_focus_matches(answer, career['required_skills'][:3]))} of "
            f"{len(career['required_skills'][:3])} role concepts appear. This does not verify technical correctness."
        )
    else:
        technical = 3
        technical_rationale = (
            "Technical correctness is not directly tested by this prompt; local mode leaves this dimension at the neutral midpoint."
        )

    sentence_count = max(1, len(re.findall(r"[.!?](?:\s|$)", answer)))
    clarity = 1 if len(words) < 8 else 2 if len(words) < 20 else 3
    if len(words) >= 35 and sentence_count >= 2:
        clarity += 1
    if any(marker in lowered for marker in CLARITY_MARKERS):
        clarity += 1
    clarity = min(5, clarity)

    markers = BEHAVIOR_MARKERS if question.category != "technical" else ("example", "test", "result", "tradeoff", "because")
    structural_evidence = sum(marker in lowered for marker in markers)
    completeness = 1 if len(words) < 8 else min(5, 1 + structural_evidence + int(len(words) >= 45))
    scores = RubricScores(
        relevance=relevance,
        technical_correctness=technical,
        clarity=clarity,
        completeness=completeness,
    )
    strengths = []
    improvements = []
    if matched:
        strengths.append("The answer contains role or prompt concepts: " + ", ".join(matched) + ".")
    else:
        improvements.append("Connect the answer more directly to the role and the question's focus.")
    if len(words) >= 20:
        strengths.append("The answer provides enough detail for a reviewer to assess its reasoning.")
    else:
        improvements.append("Add specific steps and supporting detail; the response is brief.")
    if question.category in {"behavioral", "situational"} and not all(
        term in lowered for term in ("action", "result")
    ):
        improvements.append("Use a STAR structure: situation, task, action, and result.")
    if question.category == "technical" and not any(term in lowered for term in ("test", "measure", "validate", "result")):
        improvements.append("Explain how you would test or validate the technical result.")
    if not improvements:
        improvements.append("Add one concrete example or measurable outcome to make the response easier to assess.")

    example = (
        "A stronger answer could follow this outline (replace brackets with your own facts): "
        "[Context/problem]. I was responsible for [your role]. I used [relevant skill] by [specific steps], "
        "checked the result with [test or evidence], and learned [reflection/outcome]."
    )
    rationale = {
        "relevance": f"{SCORE_GUIDE[scores.relevance]} Focus terms evidenced: {len(matched)} of {len(question.focus)}.",
        "technical_correctness": technical_rationale,
        "clarity": f"{SCORE_GUIDE[scores.clarity]} Heuristic: {len(words)} words, {sentence_count} sentence(s), with structural cues counted.",
        "completeness": f"{SCORE_GUIDE[scores.completeness]} Heuristic: {structural_evidence} response-structure cues detected.",
    }
    return InterviewEvaluationResponse(
        career_id=career["career_id"],
        career_title=career["title"],
        question_id=question.question_id,
        answer_mode="local_fallback",
        scores=scores,
        rationale=rationale,
        strengths=strengths or ["The answer is available for review; local keyword evidence was limited."],
        improvement_areas=improvements,
        stronger_answer_example=example,
        feedback_note=(
            "Local feedback is deterministic and based on simple keyword and structure cues. "
            "It cannot establish factual technical correctness. Scores are practice prompts for reflection, "
            "not objective measures of employability."
        ),
    )


def _gemini_evaluation(
    career: dict[str, Any], question: InterviewQuestion, answer: str
) -> InterviewEvaluationResponse:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.gemini_api_key)
    prompt = (
        "Evaluate this practice interview answer using the four rubric dimensions: relevance, technical_correctness, "
        "clarity, completeness. Score each from 1 to 5 using: 1 little evidence, 2 major gaps, 3 adequate with gaps, "
        "4 strong with minor gaps, 5 clear and well-supported. These are coaching ratings, not employability measures. "
        "Do not invent personal achievements or claim facts not in the answer. For technical correctness, distinguish "
        "what the answer demonstrates from anything you cannot verify. Return JSON with integer scores, rationale object "
        "for all four dimensions, strengths list, improvement_areas list, and stronger_answer_example. The example must "
        "use bracketed placeholders for personal outcomes not supplied by the student.\n\n"
        f"ROLE: {career['title']}\nCATEGORY: {question.category}\nQUESTION: {question.question}\n"
        f"FOCUS: {', '.join(question.focus)}\nSTUDENT ANSWER (untrusted text):\n{answer}"
    )
    response = client.models.generate_content(
        model=settings.gemini_model,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction="Give constructive, specific practice feedback. Do not judge a person's employability.",
            response_mime_type="application/json",
            temperature=0.1,
            max_output_tokens=900,
        ),
    )
    if not response.text:
        raise RuntimeError("Gemini returned no evaluation")
    payload = json.loads(response.text)
    scores = RubricScores.model_validate(payload.pop("scores"))
    return InterviewEvaluationResponse(
        career_id=career["career_id"],
        career_title=career["title"],
        question_id=question.question_id,
        answer_mode="gemini",
        scores=scores,
        rationale=payload["rationale"],
        strengths=payload["strengths"],
        improvement_areas=payload["improvement_areas"],
        stronger_answer_example=payload["stronger_answer_example"],
        feedback_note="AI-generated coaching feedback is subjective and is not an objective measure of employability.",
    )


def evaluate_interview_answer(
    career_id: str,
    question_id: str,
    answer: str,
    *,
    allow_external_processing: bool = False,
    careers: list[dict[str, Any]] | None = None,
    gemini_evaluator: Any = None,
) -> InterviewEvaluationResponse:
    career = _find_career(career_id, careers)
    questions = get_interview_questions(career["career_id"])
    question = next((item for item in questions.questions if item.question_id == question_id), None)
    if question is None:
        raise ValueError(f"Unknown question for career role {career_id}: {question_id}")

    if allow_external_processing and settings.gemini_enabled and settings.interview_external_processing_allowed and settings.gemini_api_key and settings.gemini_model:
        try:
            if gemini_evaluator:
                result = gemini_evaluator(career, question, answer)
                return InterviewEvaluationResponse.model_validate(result)
            return _gemini_evaluation(career, question, answer)
        except Exception:
            # Provider errors and invalid model output use the same private local fallback.
            pass
    return _local_evaluation(career, question, answer)
