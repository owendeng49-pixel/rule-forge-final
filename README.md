<p align="center">
  <img src="docs/logo.svg" width="82" alt="RuleForge logo">
</p>

<h1 align="center">RuleForge</h1>
<p align="center"><strong>Turn business policies into logic you can test, explain, and export.</strong></p>

<p align="center">
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white">
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white">
  <img alt="Tests" src="https://img.shields.io/badge/tests-30%20passing-2f9e44">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-6157e8">
</p>

<p align="center">
  <img src="docs/preview.svg" alt="RuleForge interface preview">
</p>

## What it is

Businesses run on rules: refund windows, discounts, shipping prices, approvals, permissions, and eligibility checks. Those rules are often split between documents and code, which makes contradictions and edge cases hard to catch.

RuleForge puts the whole decision system in one place. You can build the rules, test realistic scenarios, see exactly why a result happened, catch conflicts, and export the finished logic as code.

## What you can do

- Build typed inputs and priority-based rules
- Trace every condition and action during a simulation
- Detect conflicting outcomes, impossible rules, duplicates, unknown fields, and dependency cycles
- Generate boundary and pairwise test cases from the policy itself
- Save expected outputs and rerun them as regression tests
- Export a standalone evaluator as Python, JavaScript, or JSON

The execution engine is deterministic and never uses `eval`.

## Run it on a Mac

```bash
cd ~/Downloads/ruleforge
chmod +x start.command
./start.command
```

Then open **http://127.0.0.1:8000**.

The first launch creates a virtual environment and installs the required packages.

<details>
<summary><strong>Windows, Linux, Docker, and manual setup</strong></summary>

### Windows

Double-click `start.bat`.

### Linux

```bash
chmod +x start.sh
./start.sh
```

### Docker

```bash
docker compose up --build
```

### Manual setup

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn run:app --reload --host 127.0.0.1 --port 8000
```

</details>

## How the system is organized

```text
Browser interface
       ↓
FastAPI application
       ↓
Project storage ───── SQLite locally / PostgreSQL in deployment
       ↓
Rule engine · Static analyzer · Test generator · Code exporter
```

The core logic is separated from the web layer, so it can be tested directly and moved to worker processes as the project grows.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

The suite covers rule execution, priorities, conflicts, static analysis, generated tests, regression failures, exports, API routes, security headers, and accessibility contracts.

## Deployment

The repository includes:

- `Dockerfile`
- `compose.yaml`
- `render.yaml`
- `/health` endpoint
- GitHub Actions CI
- SQLite and PostgreSQL support

See [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md) for the full steps.

## Documentation

| Document | Purpose |
|---|---|
| [`ARCHITECTURE.md`](docs/ARCHITECTURE.md) | Components and data flow |
| [`RULE_FORMAT.md`](docs/RULE_FORMAT.md) | Project, input, condition, and action schema |
| [`TESTING.md`](docs/TESTING.md) | Test strategy and commands |
| [`ACCESSIBILITY.md`](docs/ACCESSIBILITY.md) | Keyboard, screen-reader, contrast, and motion support |
| [`SECURITY.md`](docs/SECURITY.md) | Threat model and protections |

## Built for Blueprint

RuleForge was built for the Blueprint Hackathon as a complete, deployable project—not just a prototype screen. The repository includes the working app, tests, technical documentation, and deployment files.

## License

MIT
