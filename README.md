# AIvengers-AI

AIvengers-AI (CareerPath AI) is a prototype education and career guidance platform. It combines a FastAPI backend with a multipage Streamlit frontend to help a student review resume-derived skills, explore possible careers, plan learning, inspect a limited academic prediction, find evidence-based admission information, and practice interviews.

> **Prototype notice:** This application is not an admissions, hiring, or high-stakes student decision system. Career scores are compatibility scores, academic predictions are experimental, and AI feedback is for practice only. Student-specific bearer-token authorization is implemented, but this remains a prototype: use HTTPS, a strong administrator secret, rate limits, and a production deployment review before internet exposure.

## Problem statement

Students often have to interpret resumes, career requirements, learning resources, academic information, and interview preparation across separate tools. This project brings those tasks into one explainable workflow. It surfaces the evidence and gaps that led to suggestions while keeping deterministic local processing available. Optional Gemini features are disabled by default and are separately gated because prompts may contain personal or institution-related information.

## Seven major modules

1. **Student profile and journey orchestration** — stores a minimal student profile in SQLite, imports normalized resume skills/experience, and composes a journey view from existing services.
2. **Resume analysis and skill normalization** — accepts PDF/DOCX resumes, extracts explicitly present information, normalizes dictionary aliases, and retains evidence snippets. Resume bytes and full extracted text are temporary.
3. **Career recommendations** — ranks catalog roles with transparent weighted coverage for required skills, preferred skills, interests, education, and experience. Scores are compatibility scores, not employment probabilities.
4. **Skill-gap analysis** — compares normalized profile skills with required and preferred career skills, priorities, coverage, and catalog rationales.
5. **Personalized learning roadmaps** — orders known prerequisites and builds beginner/intermediate/advanced plans from a curated local resource catalog. Study estimates are approximate; missing resources are marked.
6. **Academic performance prediction** — a trained scikit-learn classifier predicts a defined mathematics grade threshold from early academic features. It is experimental, uncalibrated, and must not be used for high-stakes decisions.
7. **Student support assistants** — admission RAG retrieves from locally approved documents with citations and abstains when unsupported; interview practice offers role-specific questions and rubric-based answer feedback with a deterministic local fallback.

## Architecture

The Streamlit app is a thin client. Routes validate requests, schemas define contracts, and services share career/skill logic. SQLAlchemy persists profile fields; resumes, admission sources, and ML artifacts remain in local protected paths.

```mermaid
flowchart LR
    Learner[Student] --> UI[Streamlit multipage frontend]
    UI -->|JSON / multipart HTTP| API[FastAPI routes and Pydantic schemas]
    API --> Journey[Journey orchestration]
    Journey --> Profile[Student service / SQLAlchemy]
    Journey --> Career[Recommendation, gap, and roadmap services]
    Journey --> Model[Performance model service]
    API --> Resume[Resume parser and skill extractor]
    API --> Admission[Local admission retrieval]
    API --> Interview[Interview question and evaluation service]
    Profile --> DB[(SQLite)]
    Career --> Catalog[(Local career/resource JSON)]
    Model --> Artifacts[(Saved sklearn pipeline)]
    Admission --> Docs[(Approved local documents and TF-IDF index)]
    Admission -. optional, gated excerpts .-> Gemini[Gemini API]
    Interview -. optional, explicit consent .-> Gemini
```

### Student workflow

```mermaid
flowchart TD
    A[Create student profile] --> B[Upload PDF/DOCX resume]
    B --> C[Extract resume fields and normalize skills]
    C --> D[Review career recommendations]
    D --> E[Select career]
    E --> F[Review skill gaps]
    F --> G[Generate learning roadmap]
    A --> H{Supported academic features present?}
    H -->|Yes| I[View experimental performance estimate]
    H -->|No / invalid| J[Show unavailable or missing-data status]
    E --> K[Practice interview questions]
    A --> L[Ask admission question]
    L --> M{Approved evidence retrieved?}
    M -->|Yes| N[Answer with document/page citation]
    M -->|No| O[State information could not be verified]
```

The corresponding API sequence is documented in [docs/student-journey.md](docs/student-journey.md). Additional system and data-flow diagrams are in [docs/system-architecture.md](docs/system-architecture.md) and [docs/data-flow-diagrams.md](docs/data-flow-diagrams.md).

## Repository layout

```text
backend/
  models/          SQLAlchemy persistence models
  routers/         FastAPI endpoints
  schemas/         Pydantic request/response contracts
  services/        Resume, matching, learning, RAG, model, and journey logic
frontend/
  app.py            Streamlit Dashboard
  pages/            Eight multipage workflow pages
  api_client.py     HTTP adapter to FastAPI
data/               Career, learning-resource, and prerequisite catalogs
models/             Saved performance pipeline and evaluation metadata
scripts/            Admission ingestion and performance training commands
tests/              Unit, route/service integration, and evaluation tests
tests/fixtures/     Small synthetic/manual evaluation examples
docs/               Setup, module, privacy, dataset, and validation guides
```

## Technology stack

- Python 3.12 (the development/test environment used for this submission)
- FastAPI, Pydantic, Uvicorn, SQLAlchemy, SQLite
- Streamlit and HTTPX for the frontend-to-backend client
- scikit-learn, pandas, NumPy, joblib for local text retrieval and the academic pipeline
- PyMuPDF for PDF extraction; python-docx for DOCX extraction
- Google Gen AI Python SDK for optional Gemini generation; not required for local operation
- Pytest for automated tests

The direct runtime and test dependencies are pinned in `requirements.txt`. The scikit-learn/joblib versions match the saved model artifact. This is a direct-dependency requirements file, not a hash-locked environment; transitive dependencies may still change within their parent packages' constraints.

## Installation and run

Commands below are for PowerShell from the repository root. Python 3.12 is the version used during validation.

Create the virtual environment and install dependencies once:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Open two terminals at the repository root and activate `.venv` in both.

**Terminal 1 — FastAPI backend:**

```powershell
python -m uvicorn backend.main:app --reload
```

The API is available at `http://127.0.0.1:8000`; interactive OpenAPI documentation is at `http://127.0.0.1:8000/docs`.

**Terminal 2 — Streamlit frontend:**

```powershell
python -m streamlit run frontend/app.py
```

The frontend opens at `http://localhost:8501` and uses `http://127.0.0.1:8000` by default. To use another backend address, set this in the frontend terminal before launching Streamlit:

```powershell
$env:CAREERPATH_API_URL = "http://127.0.0.1:8000"
python -m streamlit run frontend/app.py
```

The UI pages are Dashboard, Student Profile, Resume Analyzer, Career Recommendations, Skill-Gap Analysis, Learning Roadmap, Student Performance Prediction, Admission Assistant, and Interview Practice.

## Environment variables and Gemini

Copy `.env.example` to `.env` for backend configuration. `.env` is ignored by Git. Never commit a real key or paste it into a frontend setting, issue, or screenshot.

| Variable | Default | Purpose |
|---|---|---|
| `APP_ENV` | `development` | Environment label. |
| `DATABASE_URL` | `sqlite:///./data/aivengers_ai.db` | SQLAlchemy database URL. |
| `CAREERPATH_ADMIN_TOKEN` | empty | Backend-only bearer token required to list all students and issue/rotate a student's access token. Configure a long random secret. |
| `RESUME_MAX_UPLOAD_BYTES` | `10485760` | Backend resume upload limit in bytes (10 MiB). |
| `RESUME_STORAGE_DIR` | `data/private_resumes` under project root | Temporary private resume processing directory. |
| `GEMINI_ENABLED` | `false` | Master switch for optional Gemini calls. |
| `GEMINI_API_KEY` | empty | Server-side Gemini key; keep it only in `.env` or a secret manager. |
| `GEMINI_MODEL` | empty | Gemini model name available to the configured account. |
| `ADMISSION_EXTERNAL_PROCESSING_ALLOWED` | `false` | Additional server-side gate before retrieved admission excerpts can be sent to Gemini. |
| `ADMISSION_DOCUMENTS_DIR` | `data/admission_documents/approved` | Local approved PDF/TXT/Markdown documents. |
| `ADMISSION_INDEX_PATH` | `models/admission_rag_index.joblib` | Generated local retrieval index. |
| `INTERVIEW_EXTERNAL_PROCESSING_ALLOWED` | `false` | Additional server-side gate before interview answer text can be sent to Gemini. |
| `CAREERPATH_API_URL` | `http://127.0.0.1:8000` | Frontend process environment variable; set in the terminal running Streamlit, not a Gemini secret. |

Gemini setup is optional. Place the key and model name in backend `.env`. Keep `GEMINI_ENABLED=false` for local-only use. Admission requires **both** `GEMINI_ENABLED=true` and `ADMISSION_EXTERNAL_PROCESSING_ALLOWED=true`; interview evaluation also requires `INTERVIEW_EXTERNAL_PROCESSING_ALLOWED=true` and the learner's per-request consent checkbox. These gates default off. Review applicable privacy/provider terms and obtain permission before sending data externally. Missing key, quota, or network errors use the implemented local fallbacks. Resume analysis does not send the uploaded resume to Gemini.

## Database and local data

On backend startup, SQLAlchemy creates the student table and applies the included SQLite profile-field migration. The default database is `data/aivengers_ai.db`; database files are Git-ignored. A fresh database contains no student records. Create a profile through the Student Profile page or `POST /students`. Creation returns a random owner bearer token once; the database stores only its SHA-256 hash. Keep the token securely. The UI holds it in the current Streamlit session. Existing records created before this change have no owner token and require an administrator to issue one.

Static catalog data is versioned in:

- `data/careers.json` — career roles, required/preferred skills, interests, education, and skill explanations.
- `data/learning_path_catalog.json` and `data/skill_prerequisites.json` — reviewed learning content, resource links, and known prerequisites.
- `tests/fixtures/` — synthetic/manual evaluation examples; not production student records.

The performance-training source CSV is not committed. The ignored local path is `data/raw/uci_student_performance/student-mat.csv`; see [docs/performance-prediction-dataset.md](docs/performance-prediction-dataset.md) for its source, license, download/retraining procedure, target, and limitations. The checked-in model and metadata files are `models/student_performance_pipeline.joblib` and `models/student_performance_metadata.json`.

Admission documents are not included. Add approved sources under `data/admission_documents/approved/` and run `python scripts/ingest_admission_documents.py`; details are in [docs/admission-assistant.md](docs/admission-assistant.md). The documents and generated index are ignored and must remain protected.

## API reference

All endpoints are rooted at the backend base URL (default `http://127.0.0.1:8000`). Send `Authorization: Bearer <student_access_token>` to student-owned endpoints and `Authorization: Bearer <CAREERPATH_ADMIN_TOKEN>` for administrator operations. JSON validation errors use FastAPI's `detail` response; common statuses include 400/422 for invalid input, 401 for missing/invalid credentials, 404 for missing records/catalog entries, 409 for duplicate student email, and 503 when the trained performance artifact is unavailable.

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/health` | API process liveness status (does not check database connectivity). |
| `POST` | `/students` | Create a student profile. |
| `GET` | `/students?skip=0&limit=100` | Administrator bearer token required; list profiles. |
| `GET` | `/students/{student_id}` | Student owner bearer token required. |
| `PUT` | `/students/{student_id}` | Student owner bearer token required; replace profile fields. |
| `DELETE` | `/students/{student_id}` | Student owner bearer token required; delete profile. |
| `POST` | `/students/{student_id}/resume` | Student owner bearer token required; analyze resume transiently and merge skills/experience. Multipart field: `file`. |
| `GET` | `/students/{student_id}/journey?career_id=data-analyst&available_hours_per_week=6` | Student owner bearer token required; profile readiness, recommendations, optional gap/roadmap/interview questions, performance status. |
| `POST` | `/students/{student_id}/access-token` | Administrator bearer token required; issue or rotate the owner token for an existing profile. |
| `POST` | `/students/{student_id}/access-token` | Administrator bearer token required; issue or rotate owner token for a legacy or locked profile. The returned token is shown once. |
| `POST` | `/resumes/analyze` | Analyze PDF/DOCX without attaching fields to a profile. Multipart field: `file`. |
| `GET` | `/students/{student_id}/recommendations` | Return up to three compatibility-ranked roles. |
| `POST` | `/skill-gaps/analyze` | Compare a supplied profile with a career. |
| `POST` | `/learning-paths/generate` | Generate a roadmap for a supplied profile/career/hours. |
| `POST` | `/performance/predict` | Predict the academic threshold class from validated model features. |
| `POST` | `/admissions/ask` | Ask a question against the local approved-document index. |
| `GET` | `/interviews/roles` | List interview roles. |
| `GET` | `/interviews/roles/{career_id}/questions` | Get role-specific practice questions. |
| `POST` | `/interviews/evaluate` | Evaluate an answer using rubric feedback. |

### Example requests

Create a profile (save the returned `access_token` securely; it is only returned once):

```powershell
$body = @{
  full_name = "Sample Learner"
  email = "sample.learner@example.com"
  date_of_birth = "2002-04-15"
  education_level = "undergraduate"
  skills = @("Python", "SQL")
  experience = @("Built a small data dashboard")
  academic_results = @{}
  interests = @("data", "analytics")
} | ConvertTo-Json -Depth 5
$created = Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/students -ContentType "application/json" -Body $body
$studentToken = $created.access_token
Invoke-RestMethod -Uri "http://127.0.0.1:8000/students/$($created.student_id)" -Headers @{ Authorization = "Bearer $studentToken" }
```

Analyze a resume without attaching it to a student:

```powershell
curl.exe -X POST http://127.0.0.1:8000/resumes/analyze -F "file=@resume.pdf"
```

Read journey/recommendations and select a career:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/students/1/journey
Invoke-RestMethod "http://127.0.0.1:8000/students/1/journey?career_id=data-analyst&available_hours_per_week=6"
```

Ask an admission question:

```powershell
$body = @{ question = "When do applications close?" } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/admissions/ask -ContentType "application/json" -Body $body
```

For skill-gap, roadmap, performance, and interview JSON contracts, use the interactive `/docs` page or the matching request schemas under `backend/schemas/`.

## Academic model and actual evaluation

The model predicts, at the end of the second mathematics course period, whether the final grade `G3` is below 10/20. The source is the UCI Student Performance mathematics dataset (395 rows, two Portuguese schools, 2005–2006), licensed CC BY 4.0. `G3` is excluded from features and `absences` is excluded because its timing is unclear. `G1` and `G2` are retained because they are available at the defined prediction point, although they correlate strongly with `G3`.

Training compares Logistic Regression, Decision Tree, Random Forest, and Gradient Boosting. Preprocessing stays inside the pipeline; five-fold stratified CV on the training split selects by positive-class F1. The saved model is **Random Forest** (selected on training CV F1, 0.8700), with one stratified 316/79 train/test split and seed 42. Held-out metrics recorded in `models/student_performance_metadata.json` are:

| Classifier | Accuracy | Precision | Recall | F1 | ROC-AUC | Confusion matrix¹ |
|---|---:|---:|---:|---:|---:|---|
| Logistic Regression | 0.8734 | 0.7667 | 0.8846 | 0.8214 | 0.9681 | `[[23, 3], [7, 46]]` |
| Decision Tree | 0.9114 | 0.8276 | 0.9231 | 0.8727 | 0.9144 | `[[24, 2], [5, 48]]` |
| Random Forest (saved) | 0.8861 | 0.7931 | 0.8846 | 0.8364 | 0.9615 | `[[23, 3], [6, 47]]` |
| Gradient Boosting | 0.8987 | 0.8000 | 0.9231 | 0.8571 | 0.9768 | `[[24, 2], [6, 47]]` |

¹ Actual rows and predicted columns are ordered `below_threshold`, then `at_or_above_threshold`. The operational positive class is `below_threshold`.

These are actual holdout results from the local source data and reproduced in Phase 13's training test, not a claim of general performance. The dataset is small, historic, and geographically narrow. The probability is uncalibrated, G1/G2 make the model dependent on prior grades, and external validation/fairness evaluation is not present. This output is only for supportive discussion, never exclusion or another high-stakes decision. See [the full dataset/model notes](docs/performance-prediction-dataset.md) and [Phase 13 validation report](docs/phase-13-validation-report.md).

## Tests and validation

Install dependencies, activate the virtual environment, and from the project root run:

```powershell
python -m pytest -q
```

Latest complete run: **97 passed, 0 failed** (2026-12-13), with eight upstream deprecation warnings. Coverage includes owner/admin authorization and a real local HTTP profile/journey flow, resume parsing/error and size cases, manually labelled skill/recommendation/gap metrics, the full route-handler journey, admission citations/abstention and simulated provider failures, interview fallback, performance retraining/leakage checks, and saved artifact loading/prediction. The performance test skips its retraining case if the ignored UCI CSV is not available. Frontend source compiles, and API-client tests use mock HTTP transport.

**Validation boundary:** Starlette `TestClient` and HTTPX `ASGITransport` hang on a minimal synchronous FastAPI test route in this environment; the student HTTP journey test launches Uvicorn locally instead. The full multi-module journey test also exercises route handlers/services with temporary SQLite. Gemini quota/network behavior is fault-injected; no live Gemini API calls were made. Independent human ratings are not available for the interview or recommendation benchmarks. Details and remaining validation limits are in [the Phase 13 report](docs/phase-13-validation-report.md).

## Privacy and repository hygiene

- `.env`, `.env.*` (except `.env.example`), private resume directories, local databases, raw/processed datasets, admission documents, virtual environments, and generated model artifacts by default are Git-ignored.
- The reviewed academic model and its metadata are explicit ignore exceptions; the model was trained from a public dataset and does not contain raw resume or student profile records.
- Resume file bytes and full parsed text are discarded after analysis/import. Student profile fields are stored in the local database. Interview practice is stateless. Admission documents and their index remain local unless an operator explicitly enables external excerpt processing.
- Owner routes require per-student bearer tokens; all-student listing and token recovery require `CAREERPATH_ADMIN_TOKEN`. There is no self-service recovery, rate limiting, account lockout, or token expiry. Use HTTPS and protect administrator secrets in deployment.
- This submission contains no screenshots because none were available in the repository at review time.

## Limitations, challenges, and future work

- Skill extraction is dictionary-based and can miss new skills, context, negation, and ambiguous mentions. Improve its labelled evaluation set and dictionary governance.
- Career and gap metrics use only three small manually labelled profiles/examples. Add larger, diverse expert-reviewed cases and measure subgroup impacts where lawful.
- Roadmap resource coverage and independent learner/educator review are limited; time estimates are approximate.
- Admission search uses local lexical TF-IDF rather than semantic embeddings; it can miss paraphrases. No admission corpus is shipped, scanned PDF OCR is unavailable, and factual reliability must be reviewed against official cited sources.
- The interview local evaluator is a keyword/structure heuristic; no comparison with independent human ratings is available.
- The performance model is based on a small historic dataset and one holdout split; calibration, contemporary external validation, and fairness checks remain future work.
- Add stronger account recovery, token revocation/expiry, rate limits, production database migrations, deployment configuration, and security testing before a real-user deployment.

## Suggested final Git commands

Review the files before staging. The commands below stage all non-ignored project files while `.gitignore` excludes secrets, private data, databases, and virtual environments:

```powershell
git status --short
git diff --check
git add -A
git status --short
git diff --cached --stat
git diff --cached
git commit -m "Prepare AIvengers-AI for project submission"
git push -u origin HEAD
```

Review the staged diff carefully before committing, especially any intentionally included model artifact. Do not force-add `.env`, private resumes, databases, or local/raw datasets.
