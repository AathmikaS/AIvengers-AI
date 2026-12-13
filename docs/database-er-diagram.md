# Database ER Diagram

## Design goals

Persist enough structured output to let a learner review results and reproduce the pipeline choice, while avoiding storage of resume bytes and full extracted text by default. Every user-owned record is linked to a pseudonymous session principal. A session token is stored only as a one-way hash; the raw token is held by the client and must not appear in logs.

```mermaid
erDiagram
  USER_SESSION ||--o{ RESUME_ASSET : owns
  RESUME_ASSET ||--o{ ANALYSIS_RUN : analyzed_as
  ANALYSIS_RUN ||--o{ EXTRACTED_SKILL : identifies
  SKILL ||--o{ EXTRACTED_SKILL : canonicalizes
  ANALYSIS_RUN ||--o{ RECOMMENDATION_RUN : informs
  RECOMMENDATION_RUN ||--o{ RECOMMENDATION_ITEM : contains
  CAREER_PATH ||--o{ RECOMMENDATION_ITEM : ranks
  CAREER_PATH ||--o{ CAREER_PATH_SKILL : requires_or_uses
  SKILL ||--o{ CAREER_PATH_SKILL : appears_in

  USER_SESSION {
    integer id PK
    string token_hash UK
    datetime created_at
    datetime expires_at
    datetime deleted_at
    boolean external_ai_consent
    datetime consent_updated_at
  }
  RESUME_ASSET {
    integer id PK
    integer session_id FK
    string display_name_sanitized
    string media_type
    string content_sha256
    integer byte_size
    datetime submitted_at
    string processing_status
    datetime purge_after
  }
  ANALYSIS_RUN {
    integer id PK
    integer resume_id FK
    string status
    string parser_version
    string pipeline_version
    string model_version
    string feature_version
    string provider_used
    string error_code
    datetime started_at
    datetime completed_at
  }
  SKILL {
    integer id PK
    string canonical_key UK
    string display_name
    string catalog_version
  }
  EXTRACTED_SKILL {
    integer id PK
    integer analysis_id FK
    integer skill_id FK
    float confidence
    string evidence_excerpt_hash
    integer evidence_start
    integer evidence_end
  }
  CAREER_PATH {
    integer id PK
    string catalog_key UK
    string title
    string path_type
    string description
    string catalog_version
    boolean active
  }
  CAREER_PATH_SKILL {
    integer id PK
    integer career_path_id FK
    integer skill_id FK
    string relation_type
    float importance
  }
  RECOMMENDATION_RUN {
    integer id PK
    integer analysis_id FK
    string ranker_version
    string catalog_version
    string preference_summary_json
    string status
    datetime created_at
  }
  RECOMMENDATION_ITEM {
    integer id PK
    integer recommendation_run_id FK
    integer career_path_id FK
    integer rank
    float score
    string explanation_json
  }
```

## Entity notes and constraints

- `USER_SESSION` is an anonymous, scoped principal for the initial single-user workflow. If durable accounts are added, replace this security model with a reviewed identity provider and explicit account lifecycle.
- `RESUME_ASSET` is metadata for a submitted file. In the default design, bytes are processed in memory and discarded; `purge_after` supports cleanup if a temporary file is required. `content_sha256` is optional and should be retained only if duplicate detection is needed, since hashes can still be linkable identifiers.
- `ANALYSIS_RUN` stores status and provenance, not raw text or generated narrative. Failed runs retain a safe error code, not exception text containing user input.
- `EXTRACTED_SKILL` stores structured skill identifiers and confidence. Evidence offsets refer to the transient normalized text and are not useful after the text is discarded; only retain offsets if the corresponding transient text is available to the client or if policy explicitly permits retention. `evidence_excerpt_hash` is optional and should usually be omitted.
- `CAREER_PATH`, `SKILL`, and `CAREER_PATH_SKILL` form the versioned reference catalog. In a future implementation, catalog tables may be loaded from version-controlled data and treated as read-only at runtime.
- `RECOMMENDATION_RUN` and `RECOMMENDATION_ITEM` preserve the ranking version and user-visible rationale. `preference_summary_json` must be minimized and validated; do not place free-form resume text there.
- Use `ON DELETE CASCADE` from session to owned records and from a run to its result children. Protect shared catalog rows from accidental user deletion.
- Enable SQLite foreign keys, unique constraints for stable keys, indexes on foreign keys/status/timestamps, and timezone-aware UTC timestamps.

## Data retention defaults

Recommended initial defaults: original upload bytes and full extracted text are transient and never persisted; temporary artifacts are deleted immediately after processing or by a short bounded cleanup window; session and structured results expire after a disclosed configurable period (suggested initial default 30 days); user deletion cascades immediately from the application database. Backups and filesystem recovery copies need a separate retention policy because application deletion cannot erase already-created backups.

## Migrations and reproducibility

Use schema migrations for every persistent schema change. Store immutable run provenance and catalog/model versions with outputs. Do not store fitted model binaries in SQLite. Keep SQLite and model artifacts out of Git when they contain operational or user data.
