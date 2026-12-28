# Native Installation Instructions (No Docker)

## Prerequisites
- **Node.js 22+** and **npm**
- **Python 3.12** and **uv** (`curl -LsSf https://astral.sh/uv/install.sh | sh`)
- Optional (recommended for scanned photos/PDFs): **Tesseract OCR** (`tesseract-ocr`, `tesseract-ocr-eng`, `tesseract-ocr-hin`) and `poppler-utils`

## Ubuntu / Debian
```bash
sudo apt-get update
sudo apt-get install -y python3.12 python3.12-venv tesseract-ocr tesseract-ocr-eng tesseract-ocr-hin poppler-utils libgl1
curl -LsSf https://astral.sh/uv/install.sh | sh
```
Or run `./scripts/setup_ubuntu.sh`.

## macOS (Homebrew)
```bash
brew install python@3.12 node uv tesseract tesseract-lang poppler
```

## Windows (PowerShell + winget)
```powershell
winget install Python.Python.3.12 OpenJS.NodeJS.LTS astral-sh.uv UB-Mannheim.TesseractOCR
```
Ensure Tesseract's install directory is added to `PATH`.

## Backend Setup
```bash
cd backend
cp ../.env.example .env
uv sync --extra dev --extra ocr
mkdir -p data/uploads
uv run alembic upgrade head
uv run python ../knowledge-base/ingestion/ingest.py
uv run uvicorn app.main:app --reload --port 8000
```
API docs: `http://localhost:8000/docs`

## Frontend Setup
```bash
cd frontend
echo "NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1" > .env.local
npm install
npm run dev
```
App URL: `http://localhost:3000`
