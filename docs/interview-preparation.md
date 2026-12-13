# Interview preparation assistant

## API

- `GET /interviews/roles` lists role IDs and titles from the career catalog.
- `GET /interviews/roles/{career_id}/questions` returns one technical, one behavioral, and one situational practice question for the selected role.
- `POST /interviews/evaluate` evaluates an answer to one of those questions.

Example request:

```json
{
  "career_id": "data-analyst",
  "question_id": "data-analyst:technical",
  "answer": "I would use SQL to combine the source tables, validate row counts, and explain any assumptions.",
  "allow_external_processing": false
}
```

The API does not persist questions, answers, or feedback. Requests and errors should not be body-logged by deployments. If session history is introduced later, it should be an explicit learner choice with access controls, retention limits, and deletion support.

## Rubric

Each dimension is scored from 1 to 5. The score anchors are: **1** little relevant evidence, **2** some evidence with major gaps, **3** adequate evidence with important gaps, **4** strong specific evidence with minor gaps, and **5** clear, specific, well-supported evidence. Feedback includes a rationale for each dimension, strengths, improvement areas, and a stronger-answer outline with placeholders so it does not invent the student's experience.

Local fallback is deterministic. Relevance and technical-correctness ratings use keyword evidence; clarity and completeness use answer length and simple structure cues. This cannot verify technical facts, infer intent reliably, or judge communication the way a person can. For nontechnical prompts, the local technical-correctness dimension stays at the neutral midpoint. Treat all scores as coaching prompts, never as employability measures.

Gemini is used only if `GEMINI_ENABLED=true`, `INTERVIEW_EXTERNAL_PROCESSING_ALLOWED=true`, credentials are configured in `.env`, and the individual request sets `allow_external_processing=true`. This separate request flag is explicit permission to send the submitted answer text and question context to the provider. Keep the server flag off until provider/privacy review and appropriate learner consent are in place. Missing configuration, API quota, network, or invalid model output uses the local evaluator. The application does not save Gemini prompts or answers.

## Compare feedback with human reviewers

Use a small, varied set of consented or synthetic practice answers across all three question types and several career roles. Remove names and other identifiers before review. Have at least two reviewers independently score each rubric dimension from 1 to 5 using the anchors above, without seeing the AI feedback. Ask reviewers to record a short evidence-based rationale; resolve large reviewer disagreements through discussion before comparing the AI.

Compare AI ratings to the adjudicated human ratings separately for each dimension. Report mean absolute error (the average absolute point difference), exact agreement, and agreement within one point, along with sample size and examples of disagreement. Reviewers should also judge whether strengths, improvement areas, and the example answer are accurate, constructive, and free of invented personal claims. Use disagreements to refine prompts or local heuristics, then repeat on a held-out set. Small samples are directional only; do not use the comparison to rank students or infer hiring outcomes.
