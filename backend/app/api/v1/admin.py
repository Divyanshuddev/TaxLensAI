from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.security import encrypt_secret, utcnow
from app.integrations.llm import llm_client
from app.models.audit import AnalysisJob
from app.models.auth import User
from app.models.knowledge import GovernmentRule, RuleVersion
from app.models.platform import AuditLog, Feedback, ProviderConfiguration, UsageRecord
from app.schemas.knowledge import ManualDocumentIngestRequest, RuleCreateRequest, RuleReviewAction
from app.schemas.platform import AdminUserUpdateRequest, FeedbackStatusUpdate, ProviderConfigUpdate
from app.services.auth_service import log_audit_event
from app.services.knowledge_service import (
    create_draft_rule,
    ingest_manual_document,
    sync_government_sources,
)

from app.core.database import get_db

router = APIRouter(prefix="/admin", tags=["Administration"])


@router.get("/overview")
def admin_overview(
    admin: User = Depends(require_roles("admin", "tax_reviewer")),
    db: Session = Depends(get_db),
):
    """Privacy-preserving admin metrics: NEVER returns raw private user bill contents."""
    total_users = db.scalar(select(func.count(User.id)).where(User.deleted_at.is_(None))) or 0
    total_rules = db.scalar(select(func.count(GovernmentRule.id))) or 0
    pending_rules = db.scalar(select(func.count(GovernmentRule.id)).where(GovernmentRule.review_status == "pending_review")) or 0
    failed_jobs = db.scalar(select(func.count(AnalysisJob.id)).where(AnalysisJob.status == "failed")) or 0
    open_feedback = db.scalar(select(func.count(Feedback.id)).where(Feedback.status == "open")) or 0
    total_tokens = db.scalar(select(func.coalesce(func.sum(UsageRecord.quantity), 0)).where(UsageRecord.metric == "ai_tokens")) or 0
    total_cost = db.scalar(select(func.coalesce(func.sum(UsageRecord.cost_usd), 0))) or 0
    return {
        "total_users": int(total_users),
        "total_rules": int(total_rules),
        "pending_rules": int(pending_rules),
        "failed_jobs": int(failed_jobs),
        "open_feedback": int(open_feedback),
        "total_ai_tokens": int(total_tokens),
        "total_estimated_cost_usd": float(total_cost),
        "privacy_notice": "Private user bill documents and OCR text are strictly restricted from administrative overview APIs.",
    }


@router.get("/users")
def list_users(admin: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    users = list(db.scalars(select(User).where(User.deleted_at.is_(None)).order_by(desc(User.created_at)).limit(200)).all())
    return [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role,
            "is_active": u.is_active,
            "email_verified": u.email_verified,
            "created_at": u.created_at,
        }
        for u in users
    ]


@router.patch("/users/{target_user_id}")
def update_user(
    target_user_id: str,
    payload: AdminUserUpdateRequest,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    u = db.get(User, target_user_id)
    if not u:
        raise HTTPException(status_code=404, detail="User not found.")
    if payload.role is not None:
        u.role = payload.role
    if payload.is_active is not None:
        u.is_active = payload.is_active
    log_audit_event(db, "admin.user_updated", actor_user_id=admin.id, resource_type="user", resource_id=u.id)
    db.commit()
    return {"id": u.id, "role": u.role, "is_active": u.is_active}


@router.get("/rules")
def list_all_rules(admin: User = Depends(require_roles("admin", "tax_reviewer")), db: Session = Depends(get_db)):
    rows = list(db.scalars(select(GovernmentRule).order_by(desc(GovernmentRule.updated_at))).all())
    return [
        {
            "id": r.id,
            "code": r.code,
            "title": r.title,
            "category": r.category,
            "tax_rate_percent": float(r.tax_rate_percent) if r.tax_rate_percent is not None else None,
            "notification_number": r.notification_number,
            "review_status": r.review_status,
            "supersession_status": r.supersession_status,
            "is_active": r.is_active,
            "current_version": r.current_version,
            "effective_start_date": r.effective_start_date.isoformat(),
        }
        for r in rows
    ]


@router.post("/rules", status_code=status.HTTP_201_CREATED)
def admin_create_rule(
    payload: RuleCreateRequest,
    admin: User = Depends(require_roles("admin", "tax_reviewer")),
    db: Session = Depends(get_db),
):
    try:
        rule = create_draft_rule(db, payload, admin.id)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    log_audit_event(db, "admin.rule_created", actor_user_id=admin.id, resource_type="rule", resource_id=rule.id)
    db.commit()
    return {"id": rule.id, "code": rule.code, "review_status": rule.review_status}


@router.post("/rules/{rule_id}/review")
def review_rule(
    rule_id: str,
    payload: RuleReviewAction,
    admin: User = Depends(require_roles("admin", "tax_reviewer")),
    db: Session = Depends(get_db),
):
    rule = db.get(GovernmentRule, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail="Rule not found.")
    act = payload.action
    if act == "approve":
        rule.review_status = "approved"
        rule.is_active = True
        rule.supersession_status = "active"
        rule.last_verified_at = utcnow()
    elif act == "reject":
        rule.review_status = "rejected"
        rule.is_active = False
    elif act == "archive":
        rule.review_status = "archived"
        rule.is_active = False
        rule.supersession_status = "superseded"
    elif act == "disable":
        rule.is_active = False
    elif act == "enable":
        rule.is_active = True

    rule.current_version += 1
    db.add(
        RuleVersion(
            rule_id=rule.id,
            version_number=rule.current_version,
            snapshot_json={"action": act, "review_status": rule.review_status, "is_active": rule.is_active},
            change_summary=payload.note or f"Rule {act} by {admin.role}",
            approved_by=admin.id,
            approved_at=utcnow(),
        )
    )
    log_audit_event(db, f"admin.rule_{act}", actor_user_id=admin.id, resource_type="rule", resource_id=rule.id)
    db.commit()
    return {"id": rule.id, "review_status": rule.review_status, "is_active": rule.is_active, "current_version": rule.current_version}


@router.post("/ingest-document", status_code=status.HTTP_201_CREATED)
def admin_ingest_doc(
    payload: ManualDocumentIngestRequest,
    admin: User = Depends(require_roles("admin", "tax_reviewer")),
    db: Session = Depends(get_db),
):
    try:
        doc = ingest_manual_document(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    log_audit_event(db, "admin.document_ingested", actor_user_id=admin.id, resource_type="government_document", resource_id=doc.id)
    db.commit()
    return {"id": doc.id, "title": doc.title, "document_hash": doc.document_hash, "review_status": doc.review_status}


@router.post("/sources/sync")
async def trigger_source_sync(
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    results = await sync_government_sources(db)
    log_audit_event(db, "admin.sources_synced", actor_user_id=admin.id)
    db.commit()
    return {"results": results}


@router.get("/jobs/failed")
def list_failed_jobs(admin: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    jobs = list(
        db.scalars(
            select(AnalysisJob).where(AnalysisJob.status == "failed").order_by(desc(AnalysisJob.created_at)).limit(50)
        ).all()
    )
    return [
        {
            "id": j.id,
            "status": j.status,
            "current_stage": j.current_stage,
            "error_message": j.error_message,
            "created_at": j.created_at,
        }
        for j in jobs
    ]


@router.get("/providers")
async def list_providers(admin: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    rows = list(db.scalars(select(ProviderConfiguration).order_by(ProviderConfiguration.priority)).all())
    health = await llm_client.health_check(db)
    return {
        "providers": [
            {
                "id": p.id,
                "provider_key": p.provider_key,
                "display_name": p.display_name,
                "is_enabled": p.is_enabled,
                "model_name": p.model_name,
                "base_url": p.base_url,
                "has_stored_key": bool(p.encrypted_api_key),
                "timeout_seconds": p.timeout_seconds,
                "max_tokens": p.max_tokens,
                "retry_limit": p.retry_limit,
                "daily_cost_limit_usd": float(p.daily_cost_limit_usd),
                "priority": p.priority,
            }
            for p in rows
        ],
        "health": health,
    }


@router.patch("/providers/{provider_key}")
def update_provider(
    provider_key: str,
    payload: ProviderConfigUpdate,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    rec = db.scalar(select(ProviderConfiguration).where(ProviderConfiguration.provider_key == provider_key))
    if not rec:
        raise HTTPException(status_code=404, detail="Provider configuration not found.")
    for field in ("is_enabled", "model_name", "base_url", "timeout_seconds", "max_tokens", "retry_limit", "daily_cost_limit_usd", "priority"):
        val = getattr(payload, field)
        if val is not None:
            setattr(rec, field, val)
    if payload.api_key:
        rec.encrypted_api_key = encrypt_secret(payload.api_key.strip())
    log_audit_event(db, "admin.provider_updated", actor_user_id=admin.id, resource_id=provider_key)
    db.commit()
    return {"provider_key": rec.provider_key, "is_enabled": rec.is_enabled, "has_stored_key": bool(rec.encrypted_api_key)}


@router.get("/feedback")
def list_feedback(admin: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    rows = list(db.scalars(select(Feedback).order_by(desc(Feedback.created_at)).limit(100)).all())
    return [
        {
            "id": f.id,
            "name": f.name,
            "email": f.email,
            "category": f.category,
            "subject": f.subject,
            "message": f.message,
            "status": f.status,
            "created_at": f.created_at,
        }
        for f in rows
    ]


@router.patch("/feedback/{feedback_id}")
def update_feedback_status(
    feedback_id: str,
    payload: FeedbackStatusUpdate,
    admin: User = Depends(require_roles("admin")),
    db: Session = Depends(get_db),
):
    fb = db.get(Feedback, feedback_id)
    if not fb:
        raise HTTPException(status_code=404, detail="Feedback not found.")
    fb.status = payload.status
    db.commit()
    return {"id": fb.id, "status": fb.status}


@router.get("/audit-logs")
def list_audit_logs(admin: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    rows = list(db.scalars(select(AuditLog).order_by(desc(AuditLog.created_at)).limit(200)).all())
    return [
        {
            "id": l.id,
            "actor_user_id": l.actor_user_id,
            "action": l.action,
            "resource_type": l.resource_type,
            "resource_id": l.resource_id,
            "outcome": l.outcome,
            "ip_address": l.ip_address,
            "created_at": l.created_at,
        }
        for l in rows
    ]
