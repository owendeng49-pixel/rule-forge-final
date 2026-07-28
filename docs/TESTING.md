# Testing

Run the complete suite:

```bash
pip install -r requirements-dev.txt
pytest
```

Run with coverage:

```bash
pytest --cov=app --cov-report=term-missing --cov-report=html
```

Run static checks:

```bash
python -m compileall -q app tests
node --check app/static/app.js
```

## Test layers

- **Engine unit tests:** operators, actions, priorities, runtime conflicts, and traces.
- **Analyzer unit tests:** impossible conditions, duplicate rules, unknown fields, same-priority conflicts, and dependency cycles.
- **Generator tests:** bounded generation, baseline capture, rule coverage, and intentional regression failures.
- **Export tests:** valid JSON, executable Python, and JavaScript source checks.
- **API integration tests:** CRUD, optimistic versioning, analysis, simulation, testing, exports, health, and security headers.
- **UI contract tests:** landmarks, dialogs, live regions, focus styles, reduced motion, and separation of scripts from HTML.
