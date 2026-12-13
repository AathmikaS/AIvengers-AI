# API Endpoint Specification

**Base path:** `/api/v1`  
**Transport:** HTTPS in deployed environments; JSON except multipart resume upload.  
**Authentication:** anonymous session bearer token for the initial learner flow. Generate a cryptographically random token once, return it only on session creation, store its hash server-side, and require it for all session-owned resources. A production deployment should replace or augment this with a reviewed identity mechanism.  
**OpenAPI:** FastAPI-generated schema at a deployment-configurable docs path; disable public interactive docs where operational policy requires it.

## Conventions

- JSON uses `snake_case`; timestamps are UTC RFC 3339.
- `Idempotency-Key` is accepted on operations that create runs to protect against client retries.
- Every response may include `X-Request-ID`; clients should pass no session token in query parameters.
- Errors use a stable envelope: `{"error":{"code":"...","message":"...","request_id":"...","details":{}}}`. `details` must not contain resume text, secrets, stack traces, or parser internals.
- Upload limit is configurable (initial target 5 MiB); accepted formats are PDF and DOCX. Parsing time and extracted character count also have configured limits.
- Rate limits and CORS origins are deployment settings, not permissive wildcards in production.

## Endpoints

| Method and path | Auth | Purpose | Success |
|---|---|---|---|
| `POST /sessions` | None | Create anonymous scoped session and return token plus expiry and privacy notice version. | `201` |
| `GET /sessions/me` | Bearer | Get session expiry and consent state. | `200` |
| `PATCH /sessions/me/consent` | Bearer | Set optional external-AI consent. Consent is explicit and revocable. | `200` |
| `DELETE /sessions/me` | Bearer | Delete session and owned data; idempotent. | `204` |
| `POST /resumes` | Bearer | Upload one PDF/DOCX and start resume analysis. Multipart field `file`. | `202` |
| `GET /resumes/{resume_id}` | Bearer | Get safe metadata and processing status. | `200` |
| `DELETE /resumes/{resume_id}` | Bearer | Delete resume metadata and linked results. | `204` |
| `GET /analyses/{analysis_id}` | Bearer | Get structured analysis and extraction warnings for an owned run. | `200` |
| `POST /analyses/{analysis_id}/recommendations` | Bearer | Create recommendations from analysis and optional preferences. | `201` |
| `GET /recommendations/{recommendation_run_id}` | Bearer | Get ranked career/education paths, explanations, and provenance. | `200` |
| `GET /catalog/career-paths` | Optional | Browse active catalog entries with pagination and filters. | `200` |
| `GET /catalog/skills` | Optional | Browse normalized skill catalog. | `200` |
| `GET /health/live` | None | Process liveness only. | `200` |
| `GET /health/ready` | None | Readiness of required local dependencies; no secrets or personal data. | `200` or `503` |

## Request and response contracts

### `POST /sessions`

Request:

```json
{"privacy_notice_version":"2026-01","external_ai_consent":false}
```

Response `201`:

```json
{
  "session_id":"opaque-public-id",
  "access_token":"random-secret-returned-once",
  "token_type":"bearer",
  "expires_at":"2026-12-14T12:00:00Z",
  "privacy_notice_version":"2026-01",
  "external_ai_consent":false
}
```

The implementation must avoid logging the response body or bearer token. The browser/client should hold the token in scoped session state and clear it on logout/deletion.

### `POST /resumes`

Multipart request: `file` (required). `Idempotency-Key` optional. The API derives and validates content type and filename safely; it does not trust client-supplied MIME type.

Response `202`:

```json
{
  "resume_id":"opaque-public-id",
  "analysis_id":"opaque-public-id",
  "status":"queued",
  "accepted_media_type":"application/pdf",
  "request_id":"correlation-id"
}
```

The initial implementation may finish processing before responding while preserving the `202`/status contract, or may use a background worker. Do not promise a queue until one exists.

### `GET /resumes/{resume_id}`

Response `200`:

```json
{
  "resume_id":"opaque-public-id",
  "status":"completed",
  "submitted_at":"2026-12-13T12:00:00Z",
  "media_type":"application/pdf",
  "byte_size":123456,
  "analysis_id":"opaque-public-id",
  "warnings":[]
}
```

Do not return the original file or extracted text from this metadata endpoint.

### `GET /analyses/{analysis_id}`

Response `200`:

```json
{
  "analysis_id":"opaque-public-id",
  "status":"completed",
  "skills":[{"key":"python","name":"Python","confidence":0.91}],
  "warnings":[],
  "provenance":{
    "parser_version":"pdf-parser-1",
    "pipeline_version":"skills-1",
    "model_version":"local-baseline-1",
    "catalog_version":"catalog-1",
    "provider":"local"
  }
}
```

No raw text, full evidence excerpt, or provider prompt is returned or persisted by default.

### `POST /analyses/{analysis_id}/recommendations`

Request:

```json
{
  "education_level":"undergraduate",
  "interests":["data","health"],
  "preferred_learning_modes":["online"],
  "region":"LK",
  "result_limit":10
}
```

All preference fields are optional, bounded, and validated. Avoid collecting age, gender, ethnicity, disability, or other sensitive traits for ranking.

Response `201`:

```json
{
  "recommendation_run_id":"opaque-public-id",
  "analysis_id":"opaque-public-id",
  "status":"completed",
  "items":[{
    "rank":1,
    "career_path":{"key":"data-analyst","title":"Data Analyst","path_type":"career"},
    "score":0.78,
    "matched_skills":["Python","Data analysis"],
    "skills_to_develop":["SQL"],
    "explanation":"Ranked highly because several catalog skills match the analyzed profile.",
    "limitations":["Suggestions depend on the available catalog and extracted resume text."]
  }],
  "provenance":{"ranker_version":"ranker-1","catalog_version":"catalog-1"}
}
```

Scores are relative ranking values unless separately calibrated. The response must not describe them as probability of employment or admission.

## Status and error behavior

| Status | Meaning |
|---|---|
| `400` | Malformed request or unsupported content structure. |
| `401` | Missing, expired, or invalid session credential. |
| `404` | Resource does not exist or is not owned by this session; avoid disclosing another session's records. |
| `413` | Upload or extracted content exceeds configured limit. |
| `415` | Unsupported file type. |
| `422` | Schema/domain validation failure. |
| `429` | Rate or provider usage limit. |
| `502` | Optional provider failed and no valid local response could be produced. Prefer a successful local fallback where possible. |
| `503` | Required local dependency unavailable. |

Example error:

```json
{"error":{"code":"unsupported_file_type","message":"Upload a PDF or DOCX file.","request_id":"correlation-id","details":{}}}
```

## Authorization and implementation notes

- Every lookup/update/delete for a user-owned ID must include session ownership in the repository query, not merely validate the ID first.
- Public IDs should be non-sequential opaque values; do not expose database integer keys.
- Session creation and consent updates require CSRF-aware handling when browser cookies are used. With bearer tokens, protect token storage and transport.
- Configure upload size limits at both reverse proxy and application layers. Stream uploads to bounded temporary storage only if in-memory handling is impractical; clean up on all success and failure paths.
- Keep API schemas separate from SQLAlchemy models. Unit-test service behavior and contract-test endpoints with a temporary SQLite database.
