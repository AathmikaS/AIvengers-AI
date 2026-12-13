# Phase 13: Full testing and validation report

**Run date:** 2026-12-13  
**Scope:** Current repository implementation, local UCI Student Performance mathematics dataset, and the checked-in local performance model artifact.  
**Command:** `python -m pytest -q`

## Test results

| Check | Result | Evidence / scope |
|---|---|---|
| Full unit and route/service suite | **93 passed, 0 failed** | All `tests/test_*.py` tests, 10.84 seconds from the fresh `.venv` on the final run. |
| Full student journey | **Passed** | `tests/test_journey_integration.py` creates a temporary SQLite profile, imports a PDF, verifies normalized skills, requests recommendations, skill gaps, learning roadmap and performance prediction, then exercises admission abstention and interview evaluation through the route handlers. |
| Resume invalid inputs | **Passed** | Unsupported extension, MIME mismatch, empty/malformed PDF, malformed DOCX, scanned PDF/OCR message, and oversized upload are rejected; temporary files are removed. |
| Database failure behavior | **Passed** | A simulated SQLAlchemy operational error makes the health connectivity check return `False`; duplicate-email and missing-student API handlers are also covered. |
| Gemini missing key, quota and network | **Passed with injected failures** | Missing credentials avoid provider invocation; injected 429/quota and network exceptions fall back locally for admissions and interview feedback. No live Gemini request was made. |
| Admission evidence, citations and abstention | **Passed on synthetic approved documents** | Tests verify supported answer citation/page, rejection of an unsupported numeric claim, no-match abstention, and no-index abstention. No institution-specific admission documents were available for this review. |
| Saved model load and prediction | **Passed** | The checked-in pipeline loads and predicts. The training test also serializes a fresh pipeline to temporary files, reloads it, predicts, and compares its results with saved metadata. |
| Frontend/API adapter | **Passed** | Mock transport tests check request URL/method, multipart upload, and readable validation errors. `python -m compileall -q frontend` also passed. |
| Whitespace check | **Passed** | `git diff --check` found no whitespace errors. |

The full suite emitted eight dependency warnings: AnyIO and Starlette deprecations, plus SciPy's L-BFGS deprecation during training. They did not fail tests.

### HTTP transport limitation

The journey integration test exercises real services, a temporary SQLite database, and route-handler functions, but not a single full student journey request through ASGI. In this environment, Starlette `TestClient` hung on a minimal synchronous FastAPI route with both the initially resolved HTTPX 0.29.0 and the pinned HTTPX 0.28.1; an HTTPX `ASGITransport` smoke test also hung. Endpoint registration and route-handler behavior are covered separately. As a separate live-process check, Uvicorn `/health` and `/openapi.json` and the Streamlit `/_stcore/health` endpoint were successfully queried over local loopback from the fresh environment. Recheck full HTTP journey transport in CI or an environment with a working ASGI test client.

## AI/ML validation results

### Resume and skill extraction

The manually labelled fixture in `tests/test_skills.py` produced 13 true positives, 2 false positives, and 1 false negative:

- Precision: **0.867**
- Recall: **0.929**
- F1: **0.897**

This is a small, dictionary-focused fixture. It includes a negated mention and an intentionally unsupported skill; it does not establish general resume-extraction quality. The resume analyzer's structured-field extraction is separately checked with synthetic PDF/DOCX samples, not evaluated as a broad labelled corpus.

### Career recommendations

On the three manually labelled profiles in `tests/fixtures/career_recommendation_profiles.json`:

- Weighted recommendation engine Precision@3: **0.333** (3 relevant hits / 9 slots).
- Simple skill-overlap baseline Precision@3: **0.222** (2 / 9).
- Recall@3 for the supplied relevant career labels: **1.000** (3 / 3).

The fixture includes a short human-review rationale for each profile. It is only three profiles and does not represent a blinded or independent reviewer study; these measurements are prototype checks, not evidence of broad recommendation quality.

### Skill-gap analysis

Against three manually labelled career/profile examples in `tests/fixtures/skill_gap_examples.json`, the evaluator counted 13 true positives, 0 false positives, and 0 false negatives:

- Precision: **1.000**
- Recall: **1.000**
- F1: **1.000**

The labels are small and closely mirror the career catalog's required/preferred skill lists. This score validates implementation consistency on those examples, not the catalog's completeness or real-world career requirements.

### Learning paths

Prerequisite-order tests pass for Python → Machine Learning → advanced AI skills. The documented six-criterion review rubric records two example reviews: AI Engineer **12/12**, Data Analyst **10/12**. The review notes do not identify an independent reviewer or provide a reproducible panel study; treat these as implementation review examples. Resource coverage is incomplete by design and steps without curated resources are marked `not_curated`.

### Academic performance prediction

The test suite reran training on the local UCI `student-mat.csv` and reproduced the checked-in model's held-out metrics. Dataset diagnostics: 395 records; 0 missing cells; 0 exact duplicate rows; 130 below-threshold and 265 at/above-threshold outcomes; stratified split of 316 training and 79 test records, seed 42.

| Selected model: Random Forest | Held-out result |
|---|---:|
| Accuracy | **0.8861** |
| Precision, below-threshold positive class | **0.7931** |
| Recall, below-threshold positive class | **0.8846** |
| F1, below-threshold positive class | **0.8364** |
| ROC-AUC | **0.9615** |
| Confusion matrix (actual rows and predicted columns, below then at/above) | `[[23, 3], [6, 47]]` |

Leakage review: `G3` is the target and is excluded from model features; `absences` is excluded because its availability at prediction time is unclear. The preprocessing steps live inside each pipeline and are fitted within the training-only cross-validation folds. A stratified 80/20 holdout is created before model selection; the winner is chosen using five-fold training CV F1, not holdout scores. `G1` and `G2` have strong association with `G3` but are available at the explicitly defined end-of-period-two prediction time. This means the model is not an early-term predictor. A single small historic holdout does not establish transfer, calibration, fairness, or suitability for high-stakes use.

### Admission assistant

Synthetic-document tests demonstrate retrieval, source/page citations, unsupported-number fallback, and abstention when no matching passage or no index is available. Gemini/provider errors are injected; citation grounding has not been reviewed against a live institution's documents or through a human adjudication sample. Numeric-token checking does not prove that every generated nonnumeric statement is entailed by evidence.

### Interview assistant

Rubric bounds, rationales, local fallback behavior, missing-key behavior, and quota/network fallback are tested. **AI feedback has not been compared against human reviewer ratings:** no labelled interview-answer set or independent reviewer ratings are present. Follow the human-review protocol in `docs/interview-preparation.md` before interpreting agreement or using feedback beyond practice.

## Failures and unresolved checks

- During test development, a new model-validation assertion initially looked for training/test row counts at the metadata root. The trainer stores them under `data_quality`; the assertion was corrected, and the final full suite passes.
- The first clean install resolved unpinned latest dependencies and produced five failures: new FastAPI route registration representation broke route-introspection tests, and scikit-learn 1.10 could not deserialize the saved 1.5.2 estimator; its training results also differed. Direct requirements are now pinned, including the saved model's scikit-learn/joblib versions. After reinstalling the pinned stack into the fresh `.venv`, all 93 tests passed and model retraining reproduced saved metrics.
- The ASGI HTTP-client smoke test remains blocked by the environment-level hang described above. This report does not count it as a passing test.
- No live Gemini call was made; provider behavior is validated with injected missing-key, quota, and network failures.
- No independent human-rating study was available for recommendations, roadmaps, or interviews. Existing small fixture notes and roadmap rubric examples are documented with their limits above.
