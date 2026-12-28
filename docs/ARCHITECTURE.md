# TaxLens AI — System Architecture

## Monorepo Layout
- `frontend/` — Next.js 16 App Router, React 19, TypeScript, Tailwind CSS v4, TanStack Query, Recharts, PDF.js, RHF + Zod, installable PWA (private APIs excluded from service-worker cache).
- `backend/` — FastAPI Python 3.12, SQLAlchemy 2.x (35 normalized tables), Alembic, Pydantic v2, LangGraph 8-agent orchestration, pure Python `Decimal` calculation engine, PyMuPDF + Pillow + OpenCV/Tesseract/PaddleOCR adapters, ReportLab/DOCX/XLSX/CSV/JSON report exports.
- `knowledge-base/` — Real Indian government source registry, JSON Schema, verified baseline rules (including GST 2.0 cutover effective 22 Sep 2025 & CCPA service charge guidelines upheld Mar 2025), and CLI ingestion script.

## 8-Agent LangGraph Workflow
1. **Document Intelligence** — Deterministic Indian invoice extraction + OCR metadata + bounding boxes.
2. **Bill Classification** — Classifies across 22 categories; always honors explicit user override.
3. **Tax Research** — Date- and condition-aware SQL lookup over approved, versioned rules.
4. **Government Regulation** — Consumer protection & fee restriction lookup.
5. **Calculation Engine** — Pure Python `Decimal` (zero LLM arithmetic!).
6. **Compliance Verification** — Checks arithmetic drift, GST splits, service charges, MRP caps, duplicates, GSTIN Mod-36 checksum.
7. **Evidence Verification** — Enforces citation grounding, effective dates, supersession warnings; downgrades unsupported findings.
8. **Final Report** — Honest evidence coverage (never 100% when facts are unverified), EN/HI summary (optional LLM enrichment only with explicit consent).
