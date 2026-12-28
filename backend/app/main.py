import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

import app.models  # noqa: F401
from app.api.v1.router import api_router
from app.core.config import settings
from app.core.database import SessionLocal, engine
from app.core.logging import configure_logging
from app.core.rate_limit import rate_limiter
from app.models.base import Base
from app.rules.seed_data import seed_baseline_data

configure_logging("DEBUG" if settings.debug else "INFO")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure schema exists for local SQLite development; Alembic manages production migrations.
    if settings.is_sqlite:
        Base.metadata.create_all(bind=engine)
    try:
        with SessionLocal() as db:
            counts = seed_baseline_data(db)
            logger.info("Knowledge base seed check complete: %s", counts)
    except Exception as exc:
        logger.warning("Startup seed skipped or deferred: %s", type(exc).__name__)
    yield


app = FastAPI(
    title="TaxLens AI API",
    description=(
        "Evidence-backed Indian bill auditing, taxation verification, government regulation checking, "
        "and consumer protection API."
    ),
    version="1.0.0",
    openapi_url=f"{settings.api_v1_prefix}/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_origin_regex=settings.allowed_origin_regex or None,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)


@app.middleware("http")
async def security_and_rate_limit_middleware(request: Request, call_next):
    # Global lightweight rate limiter (skipped for health/docs/OPTIONS)
    if (
        settings.rate_limit_enabled
        and request.method != "OPTIONS"
        and not request.url.path.endswith(("/health", "/ready", "/stream"))
    ):
        ip = request.client.host if request.client else "unknown"
        ok, retry = rate_limiter.check(f"global:{ip}", settings.rate_limit_requests_per_minute, 60)
        if not ok:
            return JSONResponse(
                status_code=429,
                content={"detail": f"Rate limit exceeded. Retry in {retry}s."},
                headers={"Retry-After": str(retry)},
            )

    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "camera=(self), microphone=(), geolocation=()")
    if settings.app_env == "production":
        response.headers.setdefault("Strict-Transport-Security", "max-age=31536000; includeSubDomains")
    return response


app.include_router(api_router, prefix=settings.api_v1_prefix)


@app.get("/", include_in_schema=False)
def root():
    return {
        "name": "TaxLens AI API",
        "tagline": "Upload. Verify. Know What You're Paying For.",
        "docs": "/docs",
        "health": f"{settings.api_v1_prefix}/health",
    }
