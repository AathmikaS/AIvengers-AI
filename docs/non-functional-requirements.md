# Non-Functional Requirements

These targets define a testable baseline for a local or small single-node deployment. They are design targets, not claims of measured performance. Before public deployment, targets must be revisited with load and security testing.

| ID | Quality | Requirement / target | Verification approach |
|---|---|---|---|
| NFR-01 | Modularity | UI, API, domain services, adapters, persistence, and ML/provider code shall be separable modules with dependency direction toward domain interfaces. | Import-boundary and unit tests; review dependency graph. |
| NFR-02 | Correctness | Request and persisted data shall be validated with typed schemas; invalid input shall fail closed. | Unit and API tests for boundary cases. |
| NFR-03 | Reproducibility | Local analysis and recommendation runs shall record code/pipeline, model, feature, catalog, and configuration versions plus random seed where applicable. | Repeat-run tests on fixed fixtures and provenance assertions. |
| NFR-04 | Model validity | Ranking/ML changes shall be evaluated against documented baselines and held-out data where labels exist; splits shall avoid leakage by person/source. | Evaluation scripts, metrics report, and regression thresholds. |
| NFR-05 | Explainability | Recommendations shall expose understandable contributing signals and limitations. | Contract tests ensure explanation fields accompany ranked results. |
| NFR-06 | Availability | Core resume analysis and recommendations shall operate without Gemini or network connectivity. | Offline integration test with provider disabled. |
| NFR-07 | Latency | For a valid resume up to the configured maximum (initial target 5 MiB), local analysis should complete within 10 seconds at the 95th percentile on the documented development reference machine, excluding user upload time. | Benchmark representative fixtures; revise target after baseline measurement. |
| NFR-08 | Resource limits | Upload size, extracted text length, parser time, and recommendation result count shall have configurable ceilings. | Boundary and stress tests; verify timeout/size failures. |
| NFR-09 | Security | Secrets shall come from environment/configuration, never source control or responses. Session-scoped records require authorization on every access. | Secret scan, authorization tests, and security review. |
| NFR-10 | Privacy | Raw resume bytes and full extracted text shall be transient by default; data minimization, consent, deletion, and retention shall be enforced. | Storage inspection, deletion integration tests, and privacy checklist. |
| NFR-11 | Reliability | External provider failure, malformed provider output, or timeout shall be contained and fall back to local output. | Fault-injection tests. |
| NFR-12 | Maintainability | Public functions, services, and schemas shall have type hints and focused responsibilities; domain errors shall be explicit. | Static checks, review, unit tests. |
| NFR-13 | Testability | Parsing, ranking, repositories, and provider clients shall be injectable behind interfaces. | Unit tests with fakes and SQLite integration tests. |
| NFR-14 | Portability | The application shall run on supported Python versions declared by the project and use portable paths/configuration. | Clean-environment setup and CI matrix. |
| NFR-15 | Observability | Structured logs shall include request/run correlation IDs and operational timings while excluding resume text, secrets, and session tokens. | Log-capture tests and review. |
| NFR-16 | Accessibility | Streamlit forms and results shall use labels, readable contrast, keyboard-accessible controls, and plain-language explanations. | Manual accessibility review and UI checks. |
| NFR-17 | Compatibility | API paths shall be versioned (initially `/api/v1`) and error responses stable enough for the Streamlit client. | Contract tests and generated OpenAPI review. |
| NFR-18 | Data integrity | SQLite foreign keys shall be enabled; repository operations that create related records shall use transactions. | Integration tests for constraints, rollback, and cascade deletion. |

## Validation and release gates

Before a user-facing release, establish baseline measurements for latency and extraction quality; document the resume fixtures and their lawful use; validate recommendation quality and subgroup impacts where suitable data exists; run unit, API, and database integration tests; and verify deletion, consent, provider-offline behavior, and secret/log handling. No model should be promoted based only on training performance.
