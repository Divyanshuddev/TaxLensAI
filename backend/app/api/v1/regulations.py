from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_current_user_optional
from app.core.database import get_db
from app.models.auth import User
from app.models.knowledge import GovernmentRule, GovernmentSource, RuleBookmark, RuleVersion
from app.rag.retriever import search_rules_hybrid
from app.schemas.knowledge import (
    GovernmentRuleOut,
    GovernmentSourceOut,
    RegulationSearchRequest,
    RuleVersionOut,
)
from app.services.knowledge_service import compute_freshness_label

router = APIRouter(prefix="/regulations", tags=["Government Knowledge"])


def _rule_out(rule: GovernmentRule, bookmarked_ids: set[str]) -> GovernmentRuleOut:
    out = GovernmentRuleOut.model_validate(rule)
    out.is_bookmarked = rule.id in bookmarked_ids
    out.freshness_label = compute_freshness_label(rule)
    return out


@router.get("/sources", response_model=list[GovernmentSourceOut])
def list_sources(db: Session = Depends(get_db)):
    rows = list(db.scalars(select(GovernmentSource).order_by(GovernmentSource.name)).all())
    return [GovernmentSourceOut.model_validate(r) for r in rows]


@router.get("", response_model=list[GovernmentRuleOut])
def list_regulations(
    category: str | None = Query(default=None),
    state_code: str | None = Query(default=None),
    include_superseded: bool = Query(default=False),
    bookmarked_only: bool = Query(default=False),
    user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    bm_ids: set[str] = set()
    if user:
        bm_ids = set(db.scalars(select(RuleBookmark.rule_id).where(RuleBookmark.user_id == user.id)).all())

    stmt = select(GovernmentRule).where(GovernmentRule.review_status == "approved")
    if not include_superseded:
        stmt = stmt.where(GovernmentRule.is_active.is_(True))
    if category:
        stmt = stmt.where(GovernmentRule.category == category)
    if state_code:
        stmt = stmt.where((GovernmentRule.state_code == state_code) | (GovernmentRule.state_code.is_(None)))
    if bookmarked_only:
        if not user:
            return []
        stmt = stmt.where(GovernmentRule.id.in_(bm_ids or {"__none__"}))

    rows = list(db.scalars(stmt.order_by(GovernmentRule.category, desc(GovernmentRule.effective_start_date))).all())
    return [_rule_out(r, bm_ids) for r in rows]


@router.post("/search")
def search_regulations(
    payload: RegulationSearchRequest,
    user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    bm_ids: set[str] = set()
    if user:
        bm_ids = set(db.scalars(select(RuleBookmark.rule_id).where(RuleBookmark.user_id == user.id)).all())

    results = search_rules_hybrid(
        db=db,
        query=payload.query,
        category=payload.category,
        state_code=payload.state_code,
        authority=payload.authority,
        effective_on=payload.effective_on,
        notification_number=payload.notification_number,
        include_superseded=payload.include_superseded,
        limit=payload.limit,
    )
    return [
        {"rule": _rule_out(rule, bm_ids).model_dump(mode="json"), "relevance_score": score}
        for rule, score in results
    ]


@router.get("/{rule_id}", response_model=GovernmentRuleOut)
def get_regulation(
    rule_id: str,
    user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    rule = db.get(GovernmentRule, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail="Regulation not found.")
    bm_ids: set[str] = set()
    if user:
        exists = db.scalar(select(RuleBookmark).where(RuleBookmark.user_id == user.id, RuleBookmark.rule_id == rule.id))
        if exists:
            bm_ids.add(rule.id)
    return _rule_out(rule, bm_ids)


@router.get("/{rule_id}/versions", response_model=list[RuleVersionOut])
def get_regulation_versions(rule_id: str, db: Session = Depends(get_db)):
    rule = db.get(GovernmentRule, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail="Regulation not found.")
    versions = list(
        db.scalars(
            select(RuleVersion).where(RuleVersion.rule_id == rule.id).order_by(desc(RuleVersion.version_number))
        ).all()
    )
    return [RuleVersionOut.model_validate(v) for v in versions]


@router.post("/{rule_id}/bookmark")
def toggle_bookmark(rule_id: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rule = db.get(GovernmentRule, rule_id)
    if not rule:
        raise HTTPException(status_code=404, detail="Regulation not found.")
    existing = db.scalar(
        select(RuleBookmark).where(RuleBookmark.user_id == user.id, RuleBookmark.rule_id == rule.id)
    )
    if existing:
        db.delete(existing)
        db.commit()
        return {"bookmarked": False}
    db.add(RuleBookmark(user_id=user.id, rule_id=rule.id))
    db.commit()
    return {"bookmarked": True}
