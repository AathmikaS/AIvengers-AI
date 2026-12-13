# Streamlit frontend

The frontend is a lightweight multipage client. It sends profile, resume, recommendation, skill-gap, roadmap, prediction, admission, and interview requests to the existing FastAPI backend. It contains no career matching, skill analysis, prediction, or AI logic of its own.

## Start locally (PowerShell, from the repository root)

Create and prepare the environment once:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Keep `.env` if it already exists; do not overwrite existing local settings. Open two terminals from `D:\AIvengers-AI`, activate the same virtual environment in each, then run:

**Terminal 1 — backend:**

```powershell
python -m uvicorn backend.main:app --reload
```

**Terminal 2 — frontend:**

```powershell
python -m streamlit run frontend/app.py
```

The API defaults to `http://127.0.0.1:8000`; Streamlit defaults to `http://localhost:8501`. If the API is elsewhere, set `CAREERPATH_API_URL` in the frontend terminal before starting Streamlit:

```powershell
$env:CAREERPATH_API_URL = "http://127.0.0.1:8000"
python -m streamlit run frontend/app.py
```

The frontend never reads or displays Gemini credentials. Optional provider configuration stays in the backend `.env` and is governed by the backend's existing consent switches.

## Pages and limitations

The Dashboard checks API reachability and loads a student journey. The other pages create/update profiles, analyze or import a resume, show recommendations and gaps, generate a roadmap, run the trained academic model, ask admission questions, and practice interviews. Use the student ID returned from profile creation on later pages.

Backend errors appear with their HTTP status and validation message. Resume size/structure, career IDs, profile existence, model availability, and other domain checks remain authoritative in FastAPI; the UI adds basic checks for empty form fields and malformed local JSON. Analysis and generated feedback remain subject to the existing module limitations, which are shown on their pages or API responses. A running backend is required; the frontend does not fall back to local business logic.
