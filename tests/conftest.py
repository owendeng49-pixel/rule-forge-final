from __future__ import annotations

import os
from pathlib import Path
import tempfile

DB_PATH = Path(tempfile.gettempdir()) / "ruleforge_test.db"
if DB_PATH.exists():
    DB_PATH.unlink()
os.environ["DATABASE_URL"] = f"sqlite:///{DB_PATH}"

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
def clean_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def shipping_project():
    from app.core.templates_data import get_template
    return get_template("shipping")
