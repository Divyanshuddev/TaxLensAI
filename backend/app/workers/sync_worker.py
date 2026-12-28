"""Standalone CLI worker for scheduled government source sync checks."""
import asyncio
import json

from app.core.database import SessionLocal
from app.services.knowledge_service import sync_government_sources


def main() -> None:
    with SessionLocal() as db:
        results = asyncio.run(sync_government_sources(db))
        print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
