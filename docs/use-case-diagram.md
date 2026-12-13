# Use-Case Diagram

The diagram describes the initial product boundary. Gemini is an optional external actor and is called only when enabled by configuration and permitted by the learner's consent choice.

```mermaid
flowchart LR
    learner[ Learner ]
    operator[ Platform operator ]
    gemini[ Gemini API optional ]
    subgraph platform[AIvengers-AI platform]
      uc1((Start scoped session))
      uc2((Review data use and consent))
      uc3((Upload resume))
      uc4((Validate and extract resume))
      uc5((Analyze skills and evidence))
      uc6((View analysis))
      uc7((Request career and education recommendations))
      uc8((View ranked recommendations and explanations))
      uc9((Refine goals and preferences))
      uc10((View prior results))
      uc11((Delete session data))
      uc12((Manage local catalog and model versions))
      uc13((Inspect health and operational status))
      uc14((Generate optional language explanation))
    end
    learner --> uc1
    learner --> uc2
    learner --> uc3
    learner --> uc6
    learner --> uc7
    learner --> uc8
    learner --> uc9
    learner --> uc10
    learner --> uc11
    uc3 -. includes .-> uc4
    uc4 -. enables .-> uc5
    uc5 --> uc6
    uc7 -. uses .-> uc5
    uc7 --> uc8
    uc9 --> uc7
    uc2 -. governs .-> uc14
    uc14 -. optional provider call .-> gemini
    operator --> uc12
    operator --> uc13
```

## Use-case notes

- **Upload and analyze:** the platform validates the file before parsing; the learner receives extraction warnings and can discard the input.
- **Request recommendations:** the platform uses the current versioned catalog and local ranking pipeline. Optional preferences are inputs, not mandatory profile fields.
- **View prior results:** access is restricted to the current session scope. Session expiration/retention behavior is configured and disclosed.
- **Delete session data:** removes database records and temporary artifacts linked to the session; deletion is idempotent.
- **Optional provider call:** only a minimized, bounded prompt is sent to Gemini after consent and only when provider use is enabled. Local output remains available if the call fails.
- **Operator actions:** catalog/model operations are deployment tasks, not learner-facing capabilities in the initial API. They should require local administrative access and be audited.
