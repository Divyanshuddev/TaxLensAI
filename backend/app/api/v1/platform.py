from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_current_user_optional
from app.core.config import settings
from app.core.database import check_database_health, get_db
from app.core.security import utcnow
from app.integrations.llm import llm_client
from app.models.auth import User
from app.models.platform import Feedback, Notification
from app.ocr.pipeline import get_available_ocr_engines
from app.rules.categories import BILL_CATEGORIES
from app.schemas.platform import FeedbackRequest, HealthOut, NotificationOut

router = APIRouter(tags=["Platform & Health"])


@router.get("/health", response_model=HealthOut)
def health():
    return HealthOut(
        status="ok",
        app=settings.app_name,
        environment=settings.app_env,
        timestamp=utcnow().isoformat(),
    )


@router.get("/ready", response_model=HealthOut)
async def ready(db: Session = Depends(get_db)):
    db_info = check_database_health()
    ocr_engines = get_available_ocr_engines()
    ai_status = await llm_client.health_check(db)
    overall = "ok" if db_info["status"] == "ok" else "degraded"
    return HealthOut(
        status=overall,
        app=settings.app_name,
        environment=settings.app_env,
        timestamp=utcnow().isoformat(),
        checks={
            "database": db_info,
            "ocr_engines": ocr_engines,
            "storage_backend": settings.storage_backend,
            "ai_providers": ai_status,
            "razorpay_configured": bool(settings.razorpay_key_id and settings.razorpay_key_secret),
            "gstin_live_api_configured": settings.gstin_api_provider != "none" and bool(settings.gstin_api_key),
            "google_oauth_configured": bool(settings.google_client_id and settings.google_client_secret),
        },
    )


@router.get("/categories")
def list_categories():
    return [
        {
            "key": c.key,
            "label_en": c.label_en,
            "label_hi": c.label_hi,
            "coverage_status": c.coverage_status,
            "jurisdiction_scope": c.jurisdiction_scope,
            "required_fields": list(c.required_fields),
            "verification_modules": list(c.verification_modules),
            "notes": c.notes,
        }
        for c in BILL_CATEGORIES
    ]


@router.get("/notifications", response_model=list[NotificationOut])
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = list(
        db.scalars(
            select(Notification).where(Notification.user_id == user.id).order_by(desc(Notification.created_at)).limit(50)
        ).all()
    )
    return [NotificationOut.model_validate(r) for r in rows]


@router.post("/notifications/{notif_id}/read")
def mark_notification_read(notif_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.scalar(select(Notification).where(Notification.id == notif_id, Notification.user_id == user.id))
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found.")
    n.is_read = True
    db.commit()
    return {"is_read": True}


@router.post("/feedback", status_code=201)
def submit_feedback(
    payload: FeedbackRequest,
    user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    fb = Feedback(
        user_id=user.id if user else None,
        name=payload.name or (user.full_name if user else None),
        email=payload.email or (user.email if user else None),
        category=payload.category,
        subject=payload.subject,
        message=payload.message,
    )
    db.add(fb)
    db.commit()
    return {"id": fb.id, "message": "Thank you! Your message has been recorded for review."}
