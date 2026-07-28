# Deployment

## Render Blueprint

1. Push the repository to GitHub.
2. Create a new Blueprint on Render.
3. Select the repository.
4. Render reads `render.yaml`, creates the web service and PostgreSQL database, then connects `DATABASE_URL` automatically.
5. After deployment, open `/health` and confirm the response is healthy.

## Docker

```bash
docker build -t ruleforge .
docker run --rm -p 8000:8000 ruleforge
```

Or:

```bash
docker compose up --build
```

## Environment variables

| Name | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./ruleforge.db` | SQLAlchemy database connection |
| `PORT` | `8000` | Server port in container deployment |

SQLite is intended for local use. PostgreSQL is the deployment target when multiple instances or durable cloud storage are needed.
