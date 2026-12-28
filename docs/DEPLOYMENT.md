# Deployment Guide — Vercel (Frontend) + Render (Backend) + Neon Postgres

## 1. Backend on Render

Create a **Web Service** on Render connected to this repository:

- **Root Directory:** `backend`
- **Runtime:** Python 3 (`PYTHON_VERSION=3.12.8`)
- **Build Command:**
  ```bash
  pip install --upgrade uv && uv sync --frozen --no-dev --extra postgres --extra s3
  ```
- **Start Command:**
  ```bash
  uv run alembic upgrade head && uv run uvicorn app.main:app --host 0.0.0.0 --port $PORT --proxy-headers --forwarded-allow-ips='*'
  ```
- **Health Check Path:** `/api/v1/health`

### Required Render Environment Variables
| Key | Value |
| --- | --- |
| `PYTHON_VERSION` | `3.12.8` |
| `APP_ENV` | `production` |
| `SECRET_KEY` | Strong random 32+ char secret (or Render `generateValue`) |
| `DATABASE_URL` | Neon **pooled** URL (`-pooler` hostname) from `.env.local` |
| `DATABASE_URL_UNPOOLED` | Neon **direct** URL (no `-pooler`) — used by Alembic migrations |
| `ALLOWED_ORIGINS` | Your Vercel URL(s), comma-separated, e.g. `https://taxlens-ai.vercel.app` |
| `ALLOWED_ORIGIN_REGEX` | Optional for Vercel previews: `^https://taxlens-ai(-[a-z0-9-]+)?\.vercel\.app$` |
| `FRONTEND_URL` | `https://taxlens-ai.vercel.app` |
| `COOKIE_SECURE` | `true` |
| `COOKIE_SAMESITE` | `none` |
| `CSRF_ENABLED` | `true` |
| `STORAGE_BACKEND` | `s3` for persistent uploads (Render disk is ephemeral; `local` works for quick tests only) |

### Optional Render Environment Variables
- **S3-Compatible Storage (AWS S3 / Cloudflare R2 / Backblaze B2):** `S3_ENDPOINT_URL`, `S3_REGION`, `S3_BUCKET`, `S3_ACCESS_KEY_ID`, `S3_SECRET_ACCESS_KEY`
- **AI Providers:** `AI_DEFAULT_PROVIDER`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `OPENROUTER_API_KEY`, `OPENROUTER_MODEL`
- **Razorpay:** `RAZORPAY_MODE` (`sandbox` or `live`), `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`
- **GSTIN Live GSP API:** `GSTIN_API_PROVIDER`, `GSTIN_API_BASE_URL`, `GSTIN_API_KEY`
- **SMTP Email:** `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`
- **Admin Bootstrap (optional):** `BOOTSTRAP_ADMIN_EMAIL`, `BOOTSTRAP_ADMIN_PASSWORD`

> Also available as a Render Blueprint via [render.yaml](../render.yaml).

---

## 2. Frontend on Vercel

Import this repository on Vercel:

- **Framework Preset:** Next.js
- **Root Directory:** `frontend`
- **Install Command:** `npm install`
- **Build Command:** `npm run build`
- **Output Directory:** `.next` (auto-detected)

### Vercel Environment Variables

**Option A — Direct to Render (supports large PDF uploads & SSE streams best):**
| Key | Value |
| --- | --- |
| `NEXT_PUBLIC_API_URL` | `https://<your-render-service>.onrender.com/api/v1` |

**Option B — Same-origin proxy via Vercel rewrites (keeps auth cookies first-party in Safari / Incognito):**
| Key | Value |
| --- | --- |
| `BACKEND_ORIGIN` | `https://<your-render-service>.onrender.com` |
| `NEXT_PUBLIC_API_URL` | `/api/v1` |

> Note: Option B proxies `/api/v1/*` through Vercel, which is subject to Vercel serverless body/timeout limits on large uploads. For multi-page large PDFs or long SSE streams, Option A is recommended.

---

## 3. Post-Deploy Checks
1. Visit `https://<your-render-service>.onrender.com/api/v1/ready` — confirm `"database": {"status": "ok", "dialect": "postgresql"}`.
2. Open your Vercel URL, register a test user, upload a sample PDF from `scripts/sample_invoices/`, verify findings persist after refresh, then delete the test user.
