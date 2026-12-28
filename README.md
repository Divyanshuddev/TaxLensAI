# TaxLens AI

**Upload. Verify. Know What You're Paying For.**

TaxLens AI is an evidence-backed Indian bill auditing, tax verification, government regulation explorer, and consumer protection platform. Built natively without Docker using **Next.js 16 + React 19 + Tailwind CSS v4** and **FastAPI + Python 3.12 + SQLAlchemy 2.x + LangGraph**.

## Quick Start (Ubuntu / macOS)

See [docs/INSTALLATION.md](docs/INSTALLATION.md) for full cross-OS instructions.

```bash
# 1. Backend
cd backend
uv sync --extra dev --extra ocr
mkdir -p data/uploads
uv run alembic upgrade head
uv run python ../knowledge-base/ingestion/ingest.py
uv run uvicorn app.main:app --reload --port 8000

# 2. Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

Visit `http://localhost:3000` (Frontend) and `http://localhost:8000/docs` (OpenAPI).

## Key Architectural Guarantees
- **Deterministic Financial Math:** Pure Python `Decimal` arithmetic — LLMs never calculate taxes or totals.
- **Versioned Government Rules:** Includes GST 1.0 → **GST 2.0 (22 September 2025)** rate rationalization and **CCPA 2022 service charge guidelines (upheld Delhi HC March 2025)**.
- **Honest Verification Statuses:** Never claims a GSTIN is active from checksum alone, never claims 100% compliance when facts are missing, never simulates production Razorpay payments, and never bypasses government CAPTCHAs.
- **Privacy First:** Private document storage with signed URLs, per-user isolation, explicit external AI consent, and service workers that never cache private bill responses.

## Tests
```bash
# Backend
cd backend && uv run pytest -v

# Frontend
cd frontend && npm test && npm run typecheck && npm run build
```

## Documentation
- [Installation](docs/INSTALLATION.md)
- [Deployment (Vercel + Render + Neon + S3)](docs/DEPLOYMENT.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Security & Privacy](docs/SECURITY.md)
- [Regulatory Coverage & Limitations](docs/REGULATORY_COVERAGE.md)

*Disclaimer: TaxLens AI is an independent informational platform and is not endorsed by or affiliated with the Government of India. It does not constitute legal or chartered accountancy advice.*
