# CareerPath AI student journey

The existing modules are connected through the student profile and a read-only journey aggregation endpoint. The orchestration layer calls the existing recommendation, skill-gap, learning-path, prediction, admission, and interview services; it does not reimplement their matching or scoring logic.

## API flow

1. **Create a profile:** `POST /students` with full name, email, date of birth, education level, and optional skills, experience, interests, and academic results. The response includes a random `access_token` once; save it securely and send it as `Authorization: Bearer <token>` for that student's protected endpoints.
2. **Import a resume:** `POST /students/{student_id}/resume` as multipart form data with the `file` field. PDF/DOCX extraction is reused. Normalized skills and experience are merged into the profile; resume bytes and full extracted text are discarded. Existing profile skills/experience are retained. Extracted name, email, and education text do not overwrite profile identity or education fields.
3. **View recommendations and profile readiness:** `GET /students/{student_id}/journey`. The response includes profile completeness and recommendations. Missing skills/interests are reported as next steps; empty profiles do not cause fabricated matches.
4. **Select a career:** `GET /students/{student_id}/journey?career_id=data-analyst&available_hours_per_week=6`. The response adds skill gaps, a learning path, and role-specific practice questions, all derived from the current stored profile and shared career catalog.
5. **Review academic prediction:** The journey response includes `performance.status`: `available`, `insufficient_data`, `invalid_data`, or `model_unavailable`. Prediction only runs when `academic_results` validates against the supported model input schema. The model output remains experimental and non-high-stakes.
6. **Ask about admissions:** `POST /admissions/ask` with `{"question":"..."}`. Answers cite approved documents; if no evidence is indexed or found, the API clearly reports that it could not verify the information.
7. **Practice:** `GET /interviews/roles/{career_id}/questions` then `POST /interviews/evaluate` with the career ID, question ID, and answer. Gemini requires the existing server-side switches and explicit per-request permission; local deterministic feedback is the default.

## Response and error behavior

`GET /students/{student_id}/journey` returns 404 for a missing student or unknown career and 422 for an invalid study-hours value. `POST /students/{student_id}/resume` returns 404 for an unknown student, 400 for malformed/unsupported uploads, and 422 for scanned PDFs because OCR is unavailable. Existing email conflicts return 409, input schemas return 422, and an unavailable performance model is represented inside the journey response instead of blocking other modules.

Each legacy endpoint remains available. The journey endpoint is an aggregation convenience, not a replacement. Resume imports are stored only as extracted skills and experience, and interview sessions remain stateless. Admission documents still need to be approved and indexed locally according to [the admission assistant guide](admission-assistant.md).

## Current gaps

- Resume education descriptions are returned by the analyzer but are not mapped automatically into the profile's controlled `education_level` field; the student should review and update that field.
- The journey endpoint returns an academic prediction status but does not create missing grades or fill invalid values.
- Admission answers may be unavailable until an operator indexes approved documents. Gemini is optional and disabled unless both global settings and the applicable explicit permission are enabled.
- Resume image/scanned-PDF OCR is unsupported. Interview questions are deterministic catalog-based prompts; AI is used for evaluation only when enabled and permitted.
- Student profile create returns an owner bearer token once. The database stores only its hash; item-specific profile, resume-import, recommendation, and journey routes require that token. Listing every profile and issuing/replacing owner tokens require the backend `CAREERPATH_ADMIN_TOKEN`. Use HTTPS and keep both token types secret.
