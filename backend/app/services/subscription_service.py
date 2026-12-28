from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import utcnow
from app.models.platform import Subscription, UsageRecord

PLAN_CATALOG: dict[str, dict] = {
    "free": {
        "plan_code": "free",
        "name": "Free",
        "monthly_price_inr": Decimal("0"),
        "monthly_bill_limit": 5,
        "features": [
            "5 bill analyses per month",
            "Deterministic arithmetic & GSTIN checks",
            "Baseline government rules explorer",
            "Standard GST calculator",
        ],
    },
    "personal": {
        "plan_code": "personal",
        "name": "Personal",
        "monthly_price_inr": Decimal("49"),
        "monthly_bill_limit": 100,
        "features": [
            "100 bill analyses per month",
            "Detailed PDF/DOCX/XLSX/CSV/JSON reports",
            "Consumer complaint draft generator",
            "AI Tax & Consumer Rights assistant",
        ],
    },
    "professional": {
        "plan_code": "professional",
        "name": "Professional",
        "monthly_price_inr": Decimal("199"),
        "monthly_bill_limit": 500,
        "features": [
            "500 bill analyses per month",
            "Advanced analytics & historical trends",
            "Multi-bill comparison workspace",
            "Priority evidence export bundles",
        ],
    },
    "business": {
        "plan_code": "business",
        "name": "Business",
        "monthly_price_inr": Decimal("999"),
        "monthly_bill_limit": 5000,
        "features": [
            "Bulk invoice auditing & vendor management",
            "Team workspace with role-based permissions",
            "Duplicate invoice monitoring",
            "Configurable API key access",
        ],
    },
}


def current_period_month() -> str:
    return datetime.now(UTC).strftime("%Y-%m")


def get_or_create_subscription(db: Session, user_id: str) -> Subscription:
    sub = db.scalar(select(Subscription).where(Subscription.user_id == user_id))
    if not sub:
        sub = Subscription(
            user_id=user_id,
            plan_code="free",
            status="active",
            monthly_price_inr=Decimal("0"),
            monthly_bill_limit=5,
            current_period_start=utcnow(),
            current_period_end=utcnow() + timedelta(days=30),
        )
        db.add(sub)
        db.commit()
        db.refresh(sub)
    return sub


def get_bills_used_this_month(db: Session, user_id: str) -> int:
    pm = current_period_month()
    total = db.scalar(
        select(func.coalesce(func.sum(UsageRecord.quantity), 0)).where(
            UsageRecord.user_id == user_id,
            UsageRecord.period_month == pm,
            UsageRecord.metric == "bill_analysis",
        )
    )
    return int(total or 0)


def check_bill_analysis_quota(db: Session, user_id: str, user_role: str) -> tuple[bool, int, int]:
    if user_role == "admin":
        return True, get_bills_used_this_month(db, user_id), 999999
    sub = get_or_create_subscription(db, user_id)
    used = get_bills_used_this_month(db, user_id)
    return used < sub.monthly_bill_limit, used, sub.monthly_bill_limit


def record_usage(
    db: Session,
    user_id: str,
    metric: str,
    quantity: int = 1,
    cost_usd: Decimal = Decimal("0"),
    reference_id: str | None = None,
) -> None:
    db.add(
        UsageRecord(
            user_id=user_id,
            period_month=current_period_month(),
            metric=metric,
            quantity=quantity,
            cost_usd=cost_usd,
            reference_id=reference_id,
        )
    )
