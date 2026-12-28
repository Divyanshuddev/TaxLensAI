import hashlib

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import is_safe_external_url, utcnow
from app.models.knowledge import DocumentEmbedding, GovernmentDocument, GovernmentRule, GovernmentSource, RuleVersion
from app.schemas.knowledge import ManualDocumentIngestRequest, RuleCreateRequest


def compute_freshness_label(rule: GovernmentRule) -> str:
    if not rule.last_verified_at:
        return "unverified"
    delta_days = (utcnow() - rule.last_verified_at.replace(tzinfo=utcnow().tzinfo)).days
    if delta_days <= 30:
        return "fresh"
    if delta_days <= 120:
        return "review_soon"
    return "stale"


def ingest_manual_document(db: Session, req: ManualDocumentIngestRequest) -> GovernmentDocument:
    src = db.scalar(select(GovernmentSource).where(GovernmentSource.slug == req.source_slug))
    if not src:
        raise ValueError(f"Unknown government source slug: {req.source_slug}")
    doc_hash = hashlib.sha256(req.content_text.encode("utf-8")).hexdigest()
    existing = db.scalar(select(GovernmentDocument).where(GovernmentDocument.document_hash == doc_hash))
    if existing:
        return existing
    doc = GovernmentDocument(
        source_id=src.id,
        title=req.title,
        notification_number=req.notification_number,
        official_url=req.official_url,
        document_type=req.document_type,
        publication_date=req.publication_date,
        content_text=req.content_text,
        document_hash=doc_hash,
        last_verified_at=utcnow(),
        review_status="pending_review",
    )
    db.add(doc)
    db.flush()
    db.add(
        DocumentEmbedding(
            government_document_id=doc.id,
            chunk_text=f"{doc.title}\n{doc.notification_number or ''}\n{doc.content_text[:2000]}",
            chunk_index=0,
            embedding_model="keyword-index-v1",
            embedding_json=None,
            metadata_json={"source_slug": req.source_slug},
        )
    )
    db.commit()
    db.refresh(doc)
    return doc


def create_draft_rule(db: Session, req: RuleCreateRequest, created_by_user_id: str) -> GovernmentRule:
    existing = db.scalar(select(GovernmentRule).where(GovernmentRule.code == req.code))
    if existing:
        raise ValueError(f"Rule code '{req.code}' already exists.")
    payload = req.model_dump(mode="json")
    doc_hash = hashlib.sha256(str(sorted(payload.items())).encode("utf-8")).hexdigest()
    rule = GovernmentRule(
        code=req.code,
        title=req.title,
        summary_en=req.summary_en,
        summary_hi=req.summary_hi,
        official_url=req.official_url,
        issuing_authority=req.issuing_authority,
        notification_number=req.notification_number,
        relevant_section=req.relevant_section,
        publication_date=req.publication_date,
        effective_start_date=req.effective_start_date,
        effective_end_date=req.effective_end_date,
        jurisdiction=req.jurisdiction,
        state_code=req.state_code,
        category=req.category,
        hsn_sac_prefixes=req.hsn_sac_prefixes,
        rule_type=req.rule_type,
        tax_rate_percent=req.tax_rate_percent,
        cess_rate_percent=req.cess_rate_percent,
        conditions_text=req.conditions_text,
        exceptions_text=req.exceptions_text,
        document_hash=doc_hash,
        last_verified_at=utcnow(),
        supersedes_rule_code=req.supersedes_rule_code,
        supersession_status="draft",
        review_status="pending_review",
        is_active=False,
        current_version=1,
    )
    db.add(rule)
    db.flush()
    db.add(
        RuleVersion(
            rule_id=rule.id,
            version_number=1,
            snapshot_json=payload,
            change_summary=req.change_summary or "Draft created via admin workflow.",
            approved_by=None,
        )
    )
    db.commit()
    db.refresh(rule)
    return rule


async def sync_government_sources(db: Session) -> list[dict]:
    """
    Respectful metadata sync check for enabled sources only.
    Never bypasses CAPTCHAs, authentication, robots restrictions, or rate limits.
    """
    sources = list(db.scalars(select(GovernmentSource)).all())
    results = []
    async with httpx.AsyncClient(
        timeout=settings.gov_sync_timeout_seconds,
        headers={"User-Agent": settings.gov_sync_user_agent},
        follow_redirects=True,
    ) as client:
        for src in sources:
            if not src.sync_enabled:
                results.append(
                    {
                        "slug": src.slug,
                        "status": "manual_assisted",
                        "message": "Automated sync disabled; use manual notification/PDF ingestion queue.",
                    }
                )
                continue
            if not is_safe_external_url(src.base_url):
                src.last_sync_status = "blocked_ssrf"
                results.append({"slug": src.slug, "status": "blocked_ssrf"})
                continue
            try:
                resp = await client.head(src.base_url)
                src.last_synced_at = utcnow()
                src.last_sync_status = f"http_{resp.status_code}"
                results.append({"slug": src.slug, "status": src.last_sync_status, "http_code": resp.status_code})
            except Exception as exc:
                src.last_synced_at = utcnow()
                src.last_sync_status = f"unreachable:{type(exc).__name__}"
                results.append({"slug": src.slug, "status": src.last_sync_status})
    db.commit()
    return results
