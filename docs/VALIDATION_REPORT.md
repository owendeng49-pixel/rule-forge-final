# Validation report

Validation was run on July 22, 2026 in the build environment used to package this repository.

## Automated results

- **30 tests passed**
- **91% application-source coverage**
- Python application and test source compiled successfully
- Frontend JavaScript passed `node --check`
- Generated Python export compiled and executed inside the automated suite
- JSON and JavaScript export contracts passed
- API CRUD, optimistic version conflicts, analysis, simulation, generated tests, regression execution, downloads, health, and security headers were exercised
- Accessibility/UI contract tests passed

## HTTP smoke test

A local Uvicorn server was started and checked over HTTP:

- `/health` returned `status: ok`
- the homepage loaded successfully
- the expected product heading was present
- Content Security Policy, clickjacking, MIME-sniffing, referrer, and permissions headers were present

## Not tested here

- Building the Docker image, because Docker is not available in this environment
- Deploying to a third-party cloud account
- Browser-specific screenshot regression tests
- A full screen-reader audit

The repository includes repeatable Docker, Render, CI, accessibility, and deployment instructions for those final submission checks.
