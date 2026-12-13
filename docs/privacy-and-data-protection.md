# Privacy and Data Protection

This document records design risks and proposed controls. It is not a legal determination. Before deployment, identify applicable privacy laws and provider terms for the actual operating regions, users, and data flows.

## Data inventory

| Data | Examples | Default handling | Risk |
|---|---|---|---|
| Resume file | PDF/DOCX bytes, name, contact details | Process in memory; discard after extraction and analysis. Temporary disk use only when necessary and short-lived. | Contains direct identifiers, education/employment history, and potentially sensitive details. |
| Extracted text | Contact info, work history, skills | Transient in memory; not logged or stored by default. | Highly identifying and easy to expose through logs, prompts, or error traces. |
| Session credential | Random bearer token | Return once; client-scoped storage; store only a hash; never log. | A leaked token grants access to session data. |
| Structured analysis | Skill labels, confidence, run metadata | Persist only for disclosed retention and learner-requested history. | Can still reveal a person's qualifications and may be identifying in combination. |
| Preferences | Education level, interests, region | Optional, bounded, minimized; persist only if needed for result history. | May reveal location, goals, or personal circumstances. |
| Recommendation history | Career paths, scores, explanations | Session-scoped, deletable, expires on disclosed schedule. | Could influence consequential decisions or reveal aspirations. |
| Operational telemetry | Request IDs, timings, error codes | Aggregate/minimized; no text, file names, tokens, or raw IDs. | Logs often outlive application records and can accidentally capture PII. |
| Provider data | Minimized prompt/features sent to Gemini | Off by default until consent and provider review; do not send raw file. | External disclosure, provider retention, jurisdiction, and model-training uncertainty. |

## Main privacy risks and controls

### 1. Sensitive information in resumes

Resumes may include names, email addresses, phone numbers, addresses, photos, immigration status, disability, age, or other sensitive information that is not needed for skill matching.

**Controls:** keep bytes and full text transient; derive only fields needed for the requested use case; do not collect protected traits; avoid persisting evidence excerpts; show a clear notice before upload; restrict access by session; provide deletion; use synthetic test data.

### 2. External AI disclosure

Sending resume text to Gemini discloses personal data to a third party and may involve processing outside the application's infrastructure.

**Controls:** external AI is disabled by default; obtain separate, informed, revocable consent; explain what fields are sent and why; prefer sending minimized skills/sections over full text; remove direct identifiers where feasible; use a server-side secret; configure timeout and data limits; review current Gemini terms, retention, training, and regional processing before enabling; provide a complete local fallback. Record the provider/model identifier and consent state without storing prompts.

### 3. Cross-session access or token theft

Predictable IDs or missing ownership checks could expose another learner's analyses.

**Controls:** use high-entropy bearer tokens, store only token hashes, enforce session ownership in every repository query, use opaque public IDs, avoid token URLs, use HTTPS, keep tokens out of logs, and clear client state on deletion/logout. Anonymous bearer sessions are suitable only for a limited local/small deployment; public multi-user deployment needs a reviewed identity and recovery model.

### 4. File parser attacks and resource exhaustion

Malformed or oversized PDFs/DOCX files may exploit parser bugs or consume CPU/memory.

**Controls:** accept only required formats; validate actual file structure; cap bytes, pages, text length, and parsing time; run with least privilege and current parser dependencies; avoid macros/embedded content execution; isolate parsing if exposed to untrusted public uploads; test malformed fixtures and cleanup failure paths.

### 5. Accidental persistence in logs, errors, and backups

PII can leak through debug output, tracebacks, temporary files, SQLite copies, or backups even if application tables are minimized.

**Controls:** structured allowlisted logging; redact request bodies and authorization headers; map exceptions to safe codes; disable debug in deployment; use restrictive file permissions; document backup encryption and expiry; ensure temporary files and test artifacts are excluded from Git; test logs and database contents with synthetic canary strings.

### 6. Inference and unfair recommendations

Skills, education, location, or name-derived signals can act as proxies for protected characteristics. Poorly validated rankings may steer users unfairly.

**Controls:** exclude protected traits and unnecessary proxies; document feature definitions; report matched signals and gaps; validate relevance and subgroup performance where lawful and sufficient data exists; use diverse, documented evaluation sets; keep human judgment with the learner; do not market outputs as hiring/admission decisions or probabilities; allow correction of extracted skills and preferences.

### 7. Re-identification and linkability

Hashes, rare skill combinations, and detailed timestamps may identify a person even without a name.

**Controls:** avoid retaining file hashes unless duplicate detection requires them; avoid granular telemetry; aggregate operational metrics; keep structured data retention short; avoid publishing small-cohort statistics.

### 8. Retention and deletion gaps

Deleting a database row does not necessarily remove backups, logs, temporary files, or provider-side data.

**Controls:** publish an explicit retention schedule; cascade application deletion; clean temporary files; set log and backup expiry; document backup recovery behavior; explain provider deletion limitations before consent; periodically verify deletion with an end-to-end check.

## Proposed privacy defaults

- Gemini disabled until a deployment review and explicit user consent flow are implemented.
- No original resume or full extracted text persisted by default.
- No direct identifiers in recommendation inputs or stored explanations.
- No raw prompt/response logging. Generated output should be validated and minimized before persistence.
- Application session/results expire after a disclosed, configurable period; suggested initial default is 30 days for structured session data, with immediate learner deletion.
- Temporary upload artifacts are deleted immediately after processing or within a short bounded cleanup window.
- Synthetic fixtures only in automated tests; real resumes require separately documented consent and protected handling.

## Operational privacy checklist

Before enabling real users: publish a plain-language privacy notice; identify data controller/operator and applicable jurisdiction; review the Gemini provider's current processing terms; establish consent and revocation; configure retention and backup expiry; confirm HTTPS, file permissions, and secret handling; test session isolation/deletion/log redaction; and document incident response and user contact procedures.

## User-facing explanation

The interface should state what resume fields are processed, which results are saved and for how long, whether Gemini is enabled, what is sent externally, how local fallback works, and how to delete data. Consent to optional external processing must be separate from consent to use local analysis and must be revocable for future runs.
