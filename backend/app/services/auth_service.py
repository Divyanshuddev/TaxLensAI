import json
from datetime import timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_password,
    hash_token,
    utcnow,
    verify_password,
)
from app.models.auth import (
    User,
    UserProfile,
    UserSession,
    VerificationToken,
    Workspace,
    WorkspaceMember,
)
from app.models.bills import Bill
from app.models.consumer import Complaint, Conversation
from app.models.platform import AuditLog, Notification, Subscription


def log_audit_event(
    db: Session,
    action: str,
    actor_user_id: str | None = None,
    resource_type: str | None = None,
    resource_id: str | None = None,
    ip_address: str | None = None,
    outcome: str = "success",
    metadata: dict | None = None,
) -> None:
    db.add(
        AuditLog(
            actor_user_id=actor_user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            outcome=outcome,
            metadata_json=metadata,
        )
    )


def register_user(
    db: Session,
    email: str,
    password: str,
    full_name: str,
    state: str | None = None,
    preferred_language: str = "en",
    ai_consent_given: bool = False,
    ip_address: str | None = None,
) -> tuple[User, str]:
    normalized_email = email.lower().strip()
    existing = db.scalar(select(User).where(User.email == normalized_email))
    if existing:
        raise ValueError("An account with this email address already exists.")

    user = User(
        email=normalized_email,
        password_hash=hash_password(password),
        full_name=full_name.strip(),
        role="consumer",
        is_active=True,
        email_verified=False,
        ai_consent_given=ai_consent_given,
        ai_consent_at=utcnow() if ai_consent_given else None,
    )
    db.add(user)
    db.flush()

    db.add(
        UserProfile(
            user_id=user.id,
            state=state,
            preferred_language=preferred_language if preferred_language in {"en", "hi"} else "en",
        )
    )
    db.add(
        Subscription(
            user_id=user.id,
            plan_code="free",
            status="active",
            monthly_price_inr=Decimal("0"),
            monthly_bill_limit=5,
            current_period_start=utcnow(),
            current_period_end=utcnow() + timedelta(days=30),
        )
    )
    ws = Workspace(
        name=f"{full_name.strip()}'s Workspace",
        slug=f"personal-{user.id[:8]}",
        workspace_type="personal",
        owner_id=user.id,
        state=state,
    )
    db.add(ws)
    db.flush()
    db.add(WorkspaceMember(workspace_id=ws.id, user_id=user.id, role="owner"))

    verify_raw = generate_opaque_token(24)
    db.add(
        VerificationToken(
            user_id=user.id,
            purpose="email_verify",
            token_hash=hash_token(verify_raw),
            expires_at=utcnow() + timedelta(hours=24),
        )
    )
    db.add(
        Notification(
            user_id=user.id,
            title="Welcome to TaxLens AI",
            message="Upload your first invoice or explore official GST 2.0 and CCPA regulations.",
            kind="info",
            link_url="/scan",
        )
    )
    log_audit_event(db, "auth.register", actor_user_id=user.id, resource_type="user", resource_id=user.id, ip_address=ip_address)
    db.commit()
    db.refresh(user)
    return user, verify_raw


def create_session_tokens(
    db: Session,
    user: User,
    user_agent: str | None = None,
    ip_address: str | None = None,
    refresh_days: int = 14,
) -> tuple[str, str, str, UserSession]:
    refresh_raw = generate_opaque_token(32)
    csrf_token = generate_opaque_token(20)
    session = UserSession(
        user_id=user.id,
        refresh_token_hash=hash_token(refresh_raw),
        csrf_token=csrf_token,
        user_agent=(user_agent or "")[:500],
        ip_address=ip_address,
        expires_at=utcnow() + timedelta(days=refresh_days),
    )
    db.add(session)
    user.last_login_at = utcnow()
    db.flush()
    access_token = create_access_token(subject=user.id, role=user.role, session_id=session.id)
    db.commit()
    return access_token, refresh_raw, csrf_token, session


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    user = db.scalar(
        select(User).where(User.email == email.lower().strip(), User.deleted_at.is_(None))
    )
    if not user or not user.is_active:
        return None
    if not verify_password(password, user.password_hash):
        return None
    return user


def export_user_personal_data(db: Session, user: User) -> bytes:
    bills = list(db.scalars(select(Bill).where(Bill.user_id == user.id, Bill.deleted_at.is_(None))).all())
    complaints = list(db.scalars(select(Complaint).where(Complaint.user_id == user.id)).all())
    convos = list(db.scalars(select(Conversation).where(Conversation.user_id == user.id)).all())
    payload = {
        "exported_at_utc": utcnow().isoformat(),
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "email_verified": user.email_verified,
            "ai_consent_given": user.ai_consent_given,
            "profile": {
                "phone": user.profile.phone if user.profile else None,
                "state": user.profile.state if user.profile else None,
                "city": user.profile.city if user.profile else None,
                "preferred_language": user.profile.preferred_language if user.profile else "en",
            },
        },
        "bills": [
            {
                "id": b.id,
                "title": b.title,
                "category": b.category,
                "merchant_name": b.merchant_name,
                "invoice_number": b.invoice_number,
                "invoice_date": str(b.invoice_date) if b.invoice_date else None,
                "grand_total": str(b.grand_total) if b.grand_total is not None else None,
                "status": b.status,
            }
            for b in bills
        ],
        "complaints": [
            {"id": c.id, "subject": c.subject, "destination": c.destination, "status": c.status, "disputed_amount": str(c.disputed_amount)}
            for c in complaints
        ],
        "conversations": [
            {"id": cv.id, "title": cv.title, "message_count": len(cv.messages)}
            for cv in convos
        ],
    }
    return json.dumps(payload, indent=2, default=str).encode("utf-8")
