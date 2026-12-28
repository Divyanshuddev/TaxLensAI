from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.auth import User
from app.services.analytics_service import build_analytics_summary

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/summary")
def analytics_summary(
    category: str | None = Query(default=None),
    merchant: str | None = Query(default=None),
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
    status: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return build_analytics_summary(
        db=db,
        user_id=user.id,
        category=category,
        merchant=merchant,
        date_from=date_from,
        date_to=date_to,
        status=status,
    )


@router.get("/trends")
def analytics_trends(
    category: str | None = Query(default=None),
    date_from: str | None = Query(default=None),
    date_to: str | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    summary = build_analytics_summary(db=db, user_id=user.id, category=category, date_from=date_from, date_to=date_to)
    return {
        "monthly_trends": summary["monthly_trends"],
        "frequent_issues": summary["frequent_issues"],
    }
