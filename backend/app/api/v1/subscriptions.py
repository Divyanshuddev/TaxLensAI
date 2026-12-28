import hashlib
import json
from datetime import timedelta

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.security import utcnow
from app.integrations.razorpay import (
    create_razorpay_order,
    is_razorpay_configured,
    verify_payment_signature,
    verify_webhook_signature,
)
from app.models.auth import User
from app.models.platform import WebhookEvent
from app.schemas.platform import (
    CreateCheckoutRequest,
    SubscriptionPlanOut,
    SubscriptionStatusOut,
    VerifyPaymentRequest,
)
from app.services.auth_service import log_audit_event
from app.services.subscription_service import (
    PLAN_CATALOG,
    get_bills_used_this_month,
    get_or_create_subscription,
)

router = APIRouter(prefix="/subscriptions", tags=["Subscriptions & Billing"])


@router.get("/plans", response_model=list[SubscriptionPlanOut])
def list_plans():
    return [SubscriptionPlanOut(**plan) for plan in PLAN_CATALOG.values()]


@router.get("/me", response_model=SubscriptionStatusOut)
def my_subscription(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sub = get_or_create_subscription(db, user.id)
    used = get_bills_used_this_month(db, user.id)
    return SubscriptionStatusOut(
        plan_code=sub.plan_code,
        status=sub.status,
        monthly_price_inr=sub.monthly_price_inr,
        monthly_bill_limit=sub.monthly_bill_limit,
        bills_used_this_month=used,
        remaining_bills=max(0, sub.monthly_bill_limit - used),
        current_period_start=sub.current_period_start,
        current_period_end=sub.current_period_end,
        cancel_at_period_end=sub.cancel_at_period_end,
        razorpay_configured=is_razorpay_configured(),
        razorpay_mode=settings.razorpay_mode,
    )


@router.post("/checkout")
async def create_checkout(
    payload: CreateCheckoutRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not is_razorpay_configured():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Razorpay credentials (RAZORPAY_KEY_ID, RAZORPAY_KEY_SECRET) are not configured. "
                "TaxLens AI never simulates successful production payments."
            ),
        )
    plan = PLAN_CATALOG[payload.plan_code]
    order = await create_razorpay_order(
        amount_inr=int(plan["monthly_price_inr"]),
        receipt=f"tlx-{user.id[:8]}-{payload.plan_code}",
        notes={"user_id": user.id, "plan_code": payload.plan_code},
    )
    sub = get_or_create_subscription(db, user.id)
    sub.razorpay_order_id = order.get("id")
    sub.status = "pending_payment"
    db.commit()
    return {
        "order_id": order.get("id"),
        "amount": order.get("amount"),
        "currency": order.get("currency", "INR"),
        "key_id": settings.razorpay_key_id,
        "mode": settings.razorpay_mode,
        "plan_code": payload.plan_code,
    }


@router.post("/verify-payment")
def verify_payment(
    payload: VerifyPaymentRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not is_razorpay_configured():
        raise HTTPException(status_code=503, detail="Razorpay is not configured.")
    if not verify_payment_signature(payload.razorpay_order_id, payload.razorpay_payment_id, payload.razorpay_signature):
        raise HTTPException(status_code=400, detail="Invalid Razorpay payment signature.")

    plan = PLAN_CATALOG[payload.plan_code]
    sub = get_or_create_subscription(db, user.id)
    if sub.razorpay_payment_id == payload.razorpay_payment_id:
        return {"status": "already_processed", "plan_code": sub.plan_code}

    sub.plan_code = payload.plan_code
    sub.status = "active"
    sub.monthly_price_inr = plan["monthly_price_inr"]
    sub.monthly_bill_limit = plan["monthly_bill_limit"]
    sub.razorpay_order_id = payload.razorpay_order_id
    sub.razorpay_payment_id = payload.razorpay_payment_id
    sub.current_period_start = utcnow()
    sub.current_period_end = utcnow() + timedelta(days=30)
    sub.cancel_at_period_end = False
    log_audit_event(db, "subscription.activated", actor_user_id=user.id, metadata={"plan": payload.plan_code})
    db.commit()
    return {"status": "active", "plan_code": sub.plan_code}


@router.post("/cancel")
def cancel_subscription(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sub = get_or_create_subscription(db, user.id)
    sub.cancel_at_period_end = True
    log_audit_event(db, "subscription.cancel_requested", actor_user_id=user.id)
    db.commit()
    return {"status": sub.status, "cancel_at_period_end": True}


@router.post("/webhook")
async def razorpay_webhook(
    request: Request,
    x_razorpay_signature: str | None = Header(default=None, alias="X-Razorpay-Signature"),
    x_razorpay_event_id: str | None = Header(default=None, alias="X-Razorpay-Event-Id"),
    db: Session = Depends(get_db),
):
    if not settings.razorpay_webhook_secret:
        raise HTTPException(status_code=503, detail="Razorpay webhook secret not configured.")
    raw = await request.body()
    if not x_razorpay_signature or not verify_webhook_signature(raw, x_razorpay_signature):
        raise HTTPException(status_code=400, detail="Invalid webhook signature.")

    payload_hash = hashlib.sha256(raw).hexdigest()
    event_id = x_razorpay_event_id or payload_hash

    from sqlalchemy import select

    existing = db.scalar(
        select(WebhookEvent).where(WebhookEvent.provider == "razorpay", WebhookEvent.event_id == event_id)
    )
    if existing:
        return {"status": "duplicate_ignored"}

    try:
        body = json.loads(raw.decode("utf-8"))
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid JSON payload.")

    event_type = str(body.get("event", "unknown"))
    db.add(
        WebhookEvent(
            provider="razorpay",
            event_id=event_id,
            event_type=event_type,
            payload_hash=payload_hash,
            processed_at=utcnow(),
            status="processed",
        )
    )
    db.commit()
    return {"status": "processed", "event": event_type}
