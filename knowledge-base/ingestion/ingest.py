"""Standalone CLI utility to validate and ingest knowledge-base sources and rules into the database."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.database import SessionLocal, engine  # noqa: E402
from app.models.base import Base  # noqa: E402
from app.rules.seed_data import seed_baseline_data  # noqa: E402


def main() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        result = seed_baseline_data(db)
    print(json.dumps({"status": "ok", "inserted": result}, indent=2))


if __name__ == "__main__":
    main()
