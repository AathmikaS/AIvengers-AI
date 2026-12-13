# Functional Requirements

**Project:** AIvengers-AI — AI-Powered Education & Career Intelligence Platform  
**Status:** Architecture baseline  
**Scope:** Initial modular application; business logic is not implemented by this document.

## Purpose and scope

The platform helps a learner understand the skills evidenced by a resume, identify possible education and career paths, and inspect the reasons for those suggestions. The initial system consists of a Streamlit client, a FastAPI application, SQLite persistence through SQLAlchemy, deterministic local NLP/ML components, and an optional Gemini provider. Gemini is an enhancement, not a prerequisite for the core workflow.

Out of scope for the initial release: job applications, recruitment decisions, employer access, paid services, social features, automatic scraping of job sites, and high-stakes admission or hiring decisions.

## Actors

- **Learner:** supplies a resume and optional goals/preferences, reviews analysis and recommendations, and manages their stored data.
- **Platform operator:** configures providers and catalog/model versions, reviews operational health and aggregate errors, and performs retention maintenance. Operators should not need access to resume contents.
- **External Gemini service (optional):** receives only explicitly approved, minimized prompts when configured and available.

## Functional requirements

| ID | Requirement | Acceptance condition |
|---|---|---|
| FR-01 | The platform shall provide a Streamlit interface for resume submission, status, results, recommendations, and data deletion. | A learner can complete the supported flow without using API tools directly. |
| FR-02 | The API shall accept PDF and DOCX resumes within configured file-size limits. | Unsupported, malformed, encrypted, empty, and oversized files return a clear validation error and are not analyzed. |
| FR-03 | The API shall extract text using isolated PDF and DOCX adapters. | Each adapter returns normalized text and extraction warnings without depending on HTTP or UI code. |
| FR-04 | The system shall normalize text and derive skills and relevant evidence using a versioned local pipeline. | Repeating a run with identical input and pipeline version produces the same local output. |
| FR-05 | The system shall report extraction and analysis limitations. | Scanned/image-only PDFs or low-confidence extraction are identified; OCR is not silently assumed. |
| FR-06 | The platform shall produce career and education recommendations from a versioned local catalog and matching/ranking pipeline. | Each result includes a score or rank, matched skills, missing/adjacent skills, and an explanation of the local signals used. |
| FR-07 | Learners may provide optional goals, education level, and interests to refine recommendations. | Omitting optional inputs does not prevent resume analysis or baseline recommendations. |
| FR-08 | When enabled and consented to, Gemini may produce a bounded explanation or language refinement. | The workflow degrades to local results when credentials are absent, quota is exceeded, the request fails, or the provider is disabled. |
| FR-09 | The system shall persist only the minimum information needed for a learner's requested history and reproducibility. | Original resume bytes and full extracted text are not stored by default; persisted fields follow the ER specification and retention rules. |
| FR-10 | Learners shall be able to retrieve analysis/recommendation status and results associated with their session. | A session cannot read another session's records. |
| FR-11 | Learners shall be able to delete their session data and associated records. | Deletion removes linked records and any temporary file artifacts; the API reports completion. |
| FR-12 | The platform shall expose readiness/liveness and API schema endpoints for operations and development. | Health endpoints expose no secrets or learner data. |
| FR-13 | The system shall record model, feature, catalog, and provider provenance for each analysis. | A result identifies the versions/configuration needed to interpret or reproduce it without retaining raw resume text. |
| FR-14 | The system shall distinguish recommendation guidance from deterministic eligibility or hiring decisions. | UI and API descriptions state that suggestions are informational and require learner review. |
| FR-15 | The platform shall validate all input at API boundaries and return structured errors. | Invalid request fields and domain failures have stable error codes and do not expose stack traces. |
| FR-16 | The system shall support local development and tests without network access or Gemini credentials. | Local fixtures and deterministic fallback components support the core tests. |

## Primary workflows

1. Learner opens the Streamlit app and receives or resumes a scoped anonymous session.
2. Learner reviews data-use notice and chooses whether to use optional external AI processing.
3. Learner uploads a PDF or DOCX. The API validates file type, size, and content, then extracts and normalizes text in memory.
4. The local analysis pipeline identifies skills/evidence and records a minimized result. Optional Gemini use occurs only under the explicit consent/configuration policy.
5. The recommendation service ranks career and education catalog entries, stores provenance and explanations, and returns results.
6. Learner reviews results, optionally adjusts goals/preferences and requests a new recommendation run, or deletes their data.

## Core business rules

- A resume is untrusted input. File extension and MIME type alone are insufficient; content parsing and size limits are required.
- Local components must be sufficient for an end-to-end baseline workflow.
- External AI availability must never cause loss of locally computed results.
- Each analysis and recommendation is immutable after completion; a changed input or pipeline version creates a new run.
- Scores are ranking signals, not calibrated probabilities unless calibration is separately demonstrated and documented.
- Catalog entries and skills use stable internal identifiers and explicit catalog versions.
- A result must not infer protected characteristics or use them as recommendation features.
- Session identifiers are secrets for data access and must not be written to ordinary logs.

## Traceability

FR-01 and FR-07 map to Streamlit presentation and API request schemas. FR-02–FR-05 map to file, parsing, and analysis services. FR-06 and FR-13 map to recommendation/model services and catalog provenance. FR-08 maps to the provider abstraction. FR-09–FR-11 map to repositories and privacy controls. FR-12 and FR-15 map to the API and middleware. Corresponding use cases and flows are in `use-case-diagram.md`, `system-architecture.md`, `api-specification.md`, and `data-flow-diagrams.md`.
