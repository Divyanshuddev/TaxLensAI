#!/usr/bin/env bash
set -euo pipefail

# Native Ubuntu setup for TaxLens AI (NO Docker)
echo "==> Installing optional OCR system packages (requires sudo)..."
if command -v apt-get >/dev/null 2>&1; then
  sudo apt-get update -y
  sudo apt-get install -y python3.12 python3.12-venv tesseract-ocr tesseract-ocr-eng tesseract-ocr-hin poppler-utils libgl1
fi

echo "==> Checking uv..."
if ! command -v uv >/dev/null 2>&1; then
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi

echo "==> Installing backend dependencies..."
cd backend
uv sync --extra dev --extra ocr
mkdir -p data/uploads
uv run alembic upgrade head
uv run python ../knowledge-base/ingestion/ingest.py
cd ..

echo "==> Installing frontend dependencies..."
cd frontend
npm install
cd ..

echo "==> Setup complete! Copy .env.example to backend/.env and frontend/.env.local if needed."
echo "    Start both servers with: ./scripts/start_dev.sh"
