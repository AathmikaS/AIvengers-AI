# Data-Flow Diagrams

## Resume analysis

The default path keeps original bytes and extracted text in memory. Structured results are minimized and persisted for the session retention period. An optional Gemini call is a separate consent-gated branch.

```mermaid
flowchart LR
  learner[Learner] -->|PDF/DOCX upload| ui[Streamlit UI]
  ui -->|multipart + scoped token| api[FastAPI upload endpoint]
  api --> val{Size, format, session valid?}
  val -->|No| err[Structured error; no analysis]
  val -->|Yes| temp[Bounded in-memory bytes]
  temp --> parser[PyMuPDF or python-docx adapter]
  parser -->|normalized text + warnings| text[Transient normalized text]
  text --> local[Local analysis pipeline]
  local -->|skills, confidence, provenance| policy{External AI enabled and consented?}
  policy -->|No| result[Minimized structured result]
  policy -->|Yes| minimize[Remove identifiers and bound prompt]
  minimize --> gemini[Gemini adapter]
  gemini -->|validated output or failure| result
  result --> db[(SQLAlchemy / SQLite)]
  result --> cleanup[Discard bytes and extracted text]
  db --> api
  api -->|status and analysis result| ui
  ui --> learner
```

### Resume analysis controls

1. Enforce upload, parser-time, and extracted-text limits before ML work.
2. Reject encrypted, malformed, unsupported, and empty documents with safe errors.
3. Treat file names, embedded links, and document text as untrusted data; do not execute macros, links, or embedded content.
4. Do not log document contents or include them in exception messages.
5. If a provider call is permitted, send only the minimum text/features required, remove direct identifiers where feasible, set a short timeout, and validate structured output. Provider retention/training behavior must be checked against current provider terms before enabling deployment use.
6. Discard raw bytes and extracted text on success and every failure path. Persist only structured fields in the ERD; default to no evidence excerpts.
7. Return extraction warnings so users can correct poor source documents rather than treating missing text as missing capability.

## Career recommendation

```mermaid
flowchart LR
  learner[Learner] -->|goals and preferences| ui[Streamlit UI]
  ui -->|analysis ID + bounded preferences| api[FastAPI recommendation endpoint]
  api --> own{Session owns analysis?}
  own -->|No| err[404/authorization-safe error]
  own -->|Yes| load[Load structured skills and provenance]
  load --> catalog[Load versioned career/education catalog]
  catalog --> features[Build deterministic matching features]
  features --> rank[Local ranker and rules]
  rank --> explain[Build matched-skill and gap explanation]
  explain --> valid{Optional language explanation allowed?}
  valid -->|No| output[Validate and bound result]
  valid -->|Yes| gemini[Optional Gemini wording adapter]
  gemini -->|validated wording or fallback| output
  output --> persist[(Persist run, scores, versions)]
  persist --> api
  api -->|ranked paths and limitations| ui
  ui --> learner
```

### Recommendation controls

- Rank only from approved skill/profile fields and catalog features. Do not use protected traits or proxies known to encode them.
- Keep the local ranking result as the source of truth; generated language may explain but cannot silently change ordering or invent catalog facts.
- Store ranker and catalog versions, preference summary, scores, and explanation fields needed to reproduce the ranking.
- Cap result count and preference lengths. Normalize region/education values against controlled vocabularies where possible.
- Show that scores are relative signals and disclose catalog coverage and extraction limitations.

## Trust boundaries

The learner's browser and uploaded document are untrusted. The Streamlit-to-FastAPI link is a network boundary and requires HTTPS in deployed environments. The API-to-Gemini link is an external data disclosure boundary and must be disabled unless consent/configuration and provider review allow it. SQLite and local model/catalog files are trusted deployment assets but must have restrictive filesystem permissions and backups governed by retention policy.
