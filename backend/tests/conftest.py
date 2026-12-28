import os
import tempfile
from pathlib import Path

import pymupdf as fitz
import pytest
from fastapi.testclient import TestClient

# Configure isolated test environment BEFORE importing app modules
_tmp_dir = tempfile.mkdtemp(prefix="taxlens-test-")
os.environ["APP_ENV"] = "test"
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_tmp_dir) / 'test.db'}"
os.environ["LOCAL_STORAGE_PATH"] = str(Path(_tmp_dir) / "uploads")
os.environ["RATE_LIMIT_ENABLED"] = "false"
os.environ["SECRET_KEY"] = "test-only-super-secret-key-at-least-32-chars"
os.environ["BOOTSTRAP_ADMIN_EMAIL"] = "admin@example.com"
os.environ["BOOTSTRAP_ADMIN_PASSWORD"] = "AdminStrongPass123!"

from app.core.database import SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models.base import Base  # noqa: E402
from app.rules.seed_data import seed_baseline_data  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        seed_baseline_data(db)
    yield


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def make_synthetic_pdf(lines: list[str]) -> bytes:
    """Create a clean digital PDF invoice in memory for deterministic testing."""
    doc = fitz.open()
    page = doc.new_page(width=595, height=842)
    y = 60
    for ln in lines:
        page.insert_text((50, y), ln, fontsize=11)
        y += 20
    data = doc.tobytes()
    doc.close()
    return data
