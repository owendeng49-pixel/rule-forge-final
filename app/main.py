from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import HTMLResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from .core.analyzer import analyze_project
from .core.engine import RuleForgeError, evaluate_project, validate_project
from .core.exporter import export_project
from .core.generator import capture_baselines, generate_tests, run_tests
from .core.templates_data import TEMPLATES, get_template
from .database import Base, engine, get_db
from .models import Project
from .schemas import ProjectCreate, ProjectUpdate, ScenarioRequest, TestRequest

BASE_DIR = Path(__file__).resolve().parent
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="RuleForge API",
    description="Build, analyze, test, and export deterministic business rules.",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'; "
        "img-src 'self' data:; connect-src 'self'; font-src 'self'; frame-ancestors 'none'"
    )
    return response


def require_client_header(x_ruleforge_client: str | None = Header(default=None)) -> None:
    if x_ruleforge_client != "web":
        raise HTTPException(status_code=403, detail="Missing RuleForge client header")


def serialize(project: Project) -> dict[str, Any]:
    return {
        "id": project.id,
        "name": project.name,
        "description": project.description,
        "version": project.version,
        "definition": project.definition,
        "tests": project.tests or [],
        "created_at": project.created_at.isoformat(),
        "updated_at": project.updated_at.isoformat(),
    }


def get_project_or_404(project_id: str, db: Session) -> Project:
    project = db.get(Project, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"templates": [{"id": key, "name": value["name"], "description": value["description"]} for key, value in TEMPLATES.items()]},
    )


@app.get("/health")
def health():
    return {"status": "ok", "service": "ruleforge", "version": "1.0.0"}


@app.get("/api/templates")
def list_templates():
    return [{"id": key, **value} for key, value in TEMPLATES.items()]


@app.get("/api/projects")
def list_projects(db: Session = Depends(get_db)):
    projects = db.scalars(select(Project).order_by(Project.updated_at.desc())).all()
    return [serialize(project) for project in projects]


@app.post("/api/projects", dependencies=[Depends(require_client_header)], status_code=201)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db)):
    if payload.template_id:
        if payload.template_id not in TEMPLATES:
            raise HTTPException(status_code=400, detail="Unknown template")
        definition = get_template(payload.template_id)
        definition["name"] = payload.name or definition["name"]
        definition["description"] = payload.description or definition["description"]
    else:
        definition = payload.definition or {"name": payload.name, "description": payload.description, "inputs": [], "rules": []}
    try:
        validate_project(definition)
    except RuleForgeError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    project = Project(
        id=str(uuid4()),
        name=payload.name,
        description=payload.description,
        definition=definition,
        tests=[],
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return serialize(project)


@app.get("/api/projects/{project_id}")
def read_project(project_id: str, db: Session = Depends(get_db)):
    return serialize(get_project_or_404(project_id, db))


@app.put("/api/projects/{project_id}", dependencies=[Depends(require_client_header)])
def update_project(project_id: str, payload: ProjectUpdate, db: Session = Depends(get_db)):
    project = get_project_or_404(project_id, db)
    if payload.version != project.version:
        raise HTTPException(status_code=409, detail="This project changed in another session. Reload before saving.")
    try:
        validate_project(payload.definition)
    except RuleForgeError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    project.name = payload.name
    project.description = payload.description
    project.definition = payload.definition
    project.tests = payload.tests
    project.version += 1
    project.updated_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(project)
    return serialize(project)


@app.delete("/api/projects/{project_id}", dependencies=[Depends(require_client_header)], status_code=204)
def delete_project(project_id: str, db: Session = Depends(get_db)):
    project = get_project_or_404(project_id, db)
    db.delete(project)
    db.commit()
    return None


@app.post("/api/projects/{project_id}/analyze")
def analyze(project_id: str, db: Session = Depends(get_db)):
    project = get_project_or_404(project_id, db)
    return analyze_project(project.definition)


@app.post("/api/projects/{project_id}/simulate")
def simulate(project_id: str, payload: ScenarioRequest, db: Session = Depends(get_db)):
    project = get_project_or_404(project_id, db)
    try:
        return evaluate_project(project.definition, payload.scenario)
    except RuleForgeError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/projects/{project_id}/tests/generate")
def tests_generate(project_id: str, db: Session = Depends(get_db)):
    project = get_project_or_404(project_id, db)
    return {"tests": generate_tests(project.definition)}


@app.post("/api/projects/{project_id}/tests/capture")
def tests_capture(project_id: str, payload: TestRequest, db: Session = Depends(get_db)):
    project = get_project_or_404(project_id, db)
    return {"tests": capture_baselines(project.definition, payload.tests)}


@app.post("/api/projects/{project_id}/tests/run")
def tests_run(project_id: str, payload: TestRequest, db: Session = Depends(get_db)):
    project = get_project_or_404(project_id, db)
    return run_tests(project.definition, payload.tests)


@app.get("/api/projects/{project_id}/export/{format_name}")
def export(project_id: str, format_name: str, db: Session = Depends(get_db)):
    project = get_project_or_404(project_id, db)
    try:
        content, media_type = export_project(project.definition, format_name)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    extensions = {"python": "py", "javascript": "js", "json": "json"}
    filename = f"{project.name.lower().replace(' ', '-')}.{extensions[format_name]}"
    return PlainTextResponse(content, media_type=media_type, headers={"Content-Disposition": f'attachment; filename="{filename}"'})
