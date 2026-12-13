# System Architecture

## Overview

AIvengers-AI is a single deployable application with clear internal boundaries. Streamlit owns presentation and calls FastAPI over HTTP. FastAPI owns transport concerns and delegates to application services. Services coordinate domain logic and depend on interfaces for persistence, file extraction, local analysis, and optional external AI. SQLAlchemy implements persistence against SQLite. Scikit-learn, Pandas, and NumPy support local feature processing, ranking, and evaluation. PyMuPDF and python-docx sit behind format-specific extraction adapters.

```mermaid
flowchart TB
  learner[Learner]
  subgraph ui[Presentation]
    streamlit[Streamlit frontend\nforms, session state, result views]
  end
  subgraph api[FastAPI application]
    routes[Versioned routers]
    deps[Dependencies, auth/session scope]
    schemas[Typed request/response schemas]
    errors[Error mapping and request IDs]
  end
  subgraph app[Application and domain]
    resume_svc[Resume analysis service]
    rec_svc[Career recommendation service]
    consent_svc[Consent and data lifecycle service]
    interfaces[Repository, parser, ranker, AI provider interfaces]
  end
  subgraph adapters[Infrastructure adapters]
    parser[PDF/DOCX extraction\nPyMuPDF / python-docx]
    ml[Local NLP and ranking\nscikit-learn / pandas / NumPy]
    provider[Gemini adapter\noptional, timeout and fallback]
    sqlalchemy[SQLAlchemy repositories]
    sqlite[(SQLite database)]
    catalog[Versioned local skills/career catalog]
  end
  learner --> streamlit
  streamlit -->|HTTP JSON and multipart| routes
  routes --> deps
  routes --> schemas
  routes --> resume_svc
  routes --> rec_svc
  routes --> consent_svc
  routes --> errors
  resume_svc --> interfaces
  rec_svc --> interfaces
  consent_svc --> interfaces
  interfaces --> parser
  interfaces --> ml
  interfaces --> provider
  interfaces --> sqlalchemy
  sqlalchemy --> sqlite
  ml --> catalog
```

## Responsibilities and dependency rules

| Component | Responsibility | Must not own |
|---|---|---|
| `frontend/` | Collect inputs, show progress/errors, render results and data controls. | SQL, parsing, ranking, or provider credentials. |
| `backend/routers/` | HTTP paths, status codes, dependency injection, transport validation. | Business rules or direct SQL. |
| `backend/schemas/` | API input/output contracts and field validation. | Persistence or long-running logic. |
| `backend/services/` | Use-case orchestration, transaction boundaries, domain errors. | Framework-specific request objects or UI state. |
| `backend/models/` | SQLAlchemy table mappings and relationships. | API response shaping or ML logic. |
| `backend/ai/` | Local feature extraction/ranking, provider protocol, Gemini adapter, fallback policy, provenance. | HTTP route handling or direct UI interaction. |
| `backend/utils/` | Small cross-cutting primitives such as safe filename normalization and correlation IDs. | Broad business workflows. |
| repositories | SQLAlchemy persistence operations behind service-facing interfaces. | Resume parsing or recommendations. |
| `data/` | Development fixtures and versioned source catalogs with documented provenance. | Runtime user uploads committed to source control. |
| `models/` | Versioned, reproducible model artifacts when required. | Secrets or personal resume data. |
| `scripts/` | Explicit data preparation, evaluation, and maintenance commands. | Hidden side effects during API startup. |
| `tests/` | Unit, contract, API, and persistence tests with synthetic fixtures. | Real personal resumes unless separately authorized and protected. |

Dependencies point inward: routes call services; services depend on protocols; infrastructure adapters implement protocols. Domain/service modules should not import Streamlit, FastAPI request types, or SQLAlchemy sessions directly. The composition root creates concrete adapters and injects them.

## Suggested runtime package shape

The screenshot-based project folders remain the top-level layout. As implementation begins, small modules can be added without changing those boundaries: `backend/main.py` (app factory), `backend/config.py` (typed settings), `backend/database.py` (engine/session setup), `backend/dependencies.py`, and repository modules under `backend/`. Avoid a monolithic router or service file.

## Request and analysis lifecycle

1. Streamlit sends a multipart upload with a scoped session credential to `/api/v1/resumes`.
2. FastAPI enforces size/type limits, validates session scope, assigns a request ID, and creates a queued/in-progress record.
3. The resume service invokes the selected parser adapter. Parsing is bounded by size/time/text limits and happens in memory.
4. The local analysis component normalizes text and derives structured skills/evidence. Raw text is discarded after the service completes unless an explicit, separately designed feature requires otherwise.
5. The service persists minimized structured results and provenance within a transaction.
6. The recommendation service matches results against a versioned catalog, creates ranked explanations, and persists the result set.
7. The API returns status/result identifiers; Streamlit fetches results and renders warnings and explanations.

For the first local release, synchronous processing may be acceptable under strict limits. If measured latency or concurrency requires background work, introduce a job runner behind the service interface; do not put queue mechanics in routers.

## Gemini and fallback boundary

Define a provider protocol in `backend/ai/`. The local implementation is always available. The Gemini adapter is initialized only when credentials and configuration are present, uses a supported free-tier model selected at deployment time, applies timeouts/rate limits, sends minimized content, validates output against a typed schema, and never treats generated text as authoritative facts. Provider failure, quota exhaustion, malformed output, or disablement returns local results with a provider status. API keys are server-side environment secrets and never reach Streamlit.

## Persistence and transaction boundary

SQLite is the initial single-node database. SQLAlchemy repositories encapsulate queries; foreign keys are enabled; related writes and deletion use transactions. Schema changes require migrations before persistent user data is used. SQLite's single-writer behavior and local-file deployment constrain multi-instance scale; a future database adapter can replace SQLite without moving SQL into services.

## Configuration and environments

Configuration is loaded once from environment-backed typed settings. `.env.example` contains names and safe placeholders only. Local development defaults to Gemini disabled and synthetic fixtures. Separate development/test/runtime database paths and model/catalog versions. Startup validates configuration without logging secret values.

## Test seams

- Unit-test services with fake repositories, parsers, rankers, and providers.
- Test parser adapters using synthetic PDF/DOCX fixtures and malformed files.
- Test API routes with dependency overrides and a temporary SQLite database.
- Test provider behavior with a fake client; no live Gemini call is needed in the default suite.
- Test deterministic local results against pinned fixtures and version metadata.
- Test that deletion, session scoping, logs, and fallback behavior hold end to end.

## Deployment boundary

The initial target is local development or a trusted single-node deployment. Public multi-user hosting requires stronger identity and session management, HTTPS termination, rate limiting, robust migrations/backups, operational monitoring, data-protection review, and a deliberate decision about persistent storage and external provider processing. Streamlit and FastAPI should be reachable only through the intended deployment boundary; SQLite and secret files must not be served as static content.
