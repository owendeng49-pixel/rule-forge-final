# Architecture

RuleForge separates the web interface, persistence layer, and deterministic core so each part can be tested and scaled independently.

```text
┌──────────────────────────────┐
│ Browser                      │
│ HTML · CSS · Vanilla JS      │
└──────────────┬───────────────┘
               │ JSON over HTTP
┌──────────────▼───────────────┐
│ FastAPI application          │
│ Validation · routes · headers│
└───────┬──────────────┬───────┘
        │              │
┌───────▼───────┐  ┌───▼─────────────────────────────┐
│ SQLAlchemy    │  │ Pure core modules               │
│ Project store │  │ Engine · Analyzer · Generator   │
│ SQLite / PG   │  │ Regression runner · Exporter    │
└───────────────┘  └─────────────────────────────────┘
```

## Main modules

- `app/core/engine.py` validates and executes rules in deterministic priority order.
- `app/core/analyzer.py` performs static checks without running a scenario.
- `app/core/generator.py` creates bounded boundary and pairwise cases, captures baselines, and runs regressions.
- `app/core/exporter.py` produces portable Python, JavaScript, and JSON.
- `app/main.py` exposes the API, security headers, and HTML application.
- `app/models.py` stores versioned projects and test suites.

## Data flow

1. The browser loads or edits a project definition.
2. Save requests include the current project version.
3. The API rejects stale versions with HTTP 409 to prevent silent overwrites.
4. Analysis, simulation, and testing pass a copied definition into pure core functions.
5. Exports are generated as downloads and are never executed on the server.

## Scaling path

- Move expensive test generation to queue workers without changing the core API.
- Use PostgreSQL by setting `DATABASE_URL`.
- Run multiple stateless API containers behind a load balancer.
- Cache analysis by project ID and version.
- Store large audit traces in object storage if projects grow substantially.
