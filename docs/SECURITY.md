# Security

RuleForge treats projects as data. It does not execute user-provided Python or JavaScript.

## Current protections

- No Python `eval`, JavaScript `eval`, or dynamic code execution in the rule engine.
- Pydantic request validation and SQLAlchemy parameterized queries.
- An application-specific header on browser mutation requests.
- Content Security Policy, clickjacking protection, MIME-sniffing protection, referrer policy, and permissions policy.
- Exports are returned as downloads rather than executed by the server.
- Optimistic version checks prevent one browser session from silently overwriting another.
- Generated test counts are bounded to avoid uncontrolled combinatorial expansion.

## Production additions

A public multi-user deployment should add authentication, authorization, per-user project ownership, rate limiting, audit logs, encrypted backups, and secret management.
