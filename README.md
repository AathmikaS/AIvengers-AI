# AIvengers-AI

**AI-Powered Education & Career Intelligence Platform**

**AIvengers-AI** is the official project name for this modular Python platform. It analyzes learner-provided resumes and offers explainable education and career suggestions. The architecture uses FastAPI, Streamlit, SQLite with SQLAlchemy, and a local-first AI/ML pipeline built with scikit-learn, pandas, and NumPy. Gemini is an optional provider with local fallbacks.

> This repository currently contains the project structure and architecture documentation. Business logic has not been implemented.

## Architecture documentation

- [Functional requirements](docs/functional-requirements.md)
- [Non-functional requirements](docs/non-functional-requirements.md)
- [Use-case diagram](docs/use-case-diagram.md)
- [System architecture](docs/system-architecture.md)
- [Database ER diagram](docs/database-er-diagram.md)
- [API endpoint specification](docs/api-specification.md)
- [Resume and recommendation data flows](docs/data-flow-diagrams.md)
- [Privacy and data protection](docs/privacy-and-data-protection.md)

Diagrams are written in Mermaid so they can be reviewed and revised with the specifications.

## Planned project layout

```text
backend/       FastAPI application, domain services, persistence and AI adapters
frontend/      Streamlit client
data/          Catalog sources and local development fixtures
models/        Intentionally versioned local model artifacts
tests/         Unit, API, and persistence tests
docs/          Requirements, architecture, API, and privacy documents
scripts/       Data preparation, evaluation, and maintenance commands
```

## Technology choices

- Python, FastAPI, and Streamlit
- SQLite and SQLAlchemy for the initial single-node persistence layer
- scikit-learn, pandas, and NumPy for local analysis and ranking
- PyMuPDF and python-docx for PDF and DOCX extraction
- Gemini through a server-side adapter when enabled and consented to; local processing remains available
- Pytest for unit and integration testing

## Development setup

Choose and document a supported Python version before implementation. Create an isolated virtual environment, install `requirements.txt`, copy `.env.example` to `.env`, and keep `.env` out of version control. Gemini remains disabled by default; the local workflow is intended to work without an API key or network access.

Exact dependency versions should be selected and validated together in CI before production use. The Gemini model must be configured to a model currently available under the account's free-tier limits; do not assume model availability from a stale default.

## Run the backend foundation

From the project root, activate your virtual environment, install the dependencies, and start the API:

```powershell
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn backend.main:app --reload
```

The health endpoint is available at `http://127.0.0.1:8000/health`. Run the test suite from the project root with:

```powershell
python -m pytest -q
```

## Design principles

- Keep HTTP routes, schemas, application services, persistence, parsing, and AI providers in separate modules.
- Use typed boundaries, explicit domain errors, dependency injection, and transaction-scoped repository operations.
- Make local analysis deterministic and record model, feature, pipeline, and catalog versions.
- Validate recommendations against documented baselines; treat scores as relative ranking signals unless calibrated.
- Minimize personal data, avoid storing raw resumes and extracted text by default, support deletion, and never log document contents or credentials.
- Keep external AI optional, consent-gated, bounded, and replaceable by local fallback behavior.

## Privacy baseline

Resumes may contain sensitive personal information. The proposed default processes original files and extracted text transiently, persists only minimized structured results for a disclosed period, and scopes access to a learner session. Gemini is disabled by default and requires a separate consent and provider review before use. See the [privacy and data protection document](docs/privacy-and-data-protection.md) before implementing upload or provider features.

## Current status

Phase 1 provides the FastAPI application, health route, environment-backed SQLite/SQLAlchemy configuration, shared declarative base, and initial health/database connectivity tests. The planned admission, student management, prediction, resume analysis, career recommendation, learning path, and interview preparation modules are not implemented yet.
