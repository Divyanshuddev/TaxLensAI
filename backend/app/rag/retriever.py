import math
import re
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.knowledge import DocumentEmbedding, GovernmentRule

TOKEN_RE = re.compile(r"[a-z0-9₹%]+", re.IGNORECASE)
STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were",
    "have", "has", "not", "but", "can", "all", "any", "into", "when", "what",
    "why", "how", "bill", "tax", "rule", "under", "about", "does", "you", "your",
}


def _tokenize(text: str) -> list[str]:
    return [t.lower() for t in TOKEN_RE.findall(text or "") if len(t) > 1 and t.lower() not in STOPWORDS]


def _cosine(vec_a: list[float], vec_b: list[float]) -> float:
    if not vec_a or not vec_b or len(vec_a) != len(vec_b):
        return 0.0
    dot = sum(a * b for a, b in zip(vec_a, vec_b))
    na = math.sqrt(sum(a * a for a in vec_a))
    nb = math.sqrt(sum(b * b for b in vec_b))
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


def search_rules_hybrid(
    db: Session,
    query: str = "",
    category: str | None = None,
    state_code: str | None = None,
    authority: str | None = None,
    effective_on: date | None = None,
    notification_number: str | None = None,
    include_superseded: bool = False,
    limit: int = 30,
    query_embedding: list[float] | None = None,
) -> list[tuple[GovernmentRule, float]]:
    """
    Hybrid full-text / token-overlap + vector cosine similarity search over government rules.
    Uses portable JSON vectors locally and seamlessly supports pgvector deployments.
    """
    stmt = select(GovernmentRule).where(GovernmentRule.review_status == "approved")
    if not include_superseded:
        stmt = stmt.where(GovernmentRule.is_active.is_(True))
    if category:
        stmt = stmt.where(GovernmentRule.category == category)
    if state_code:
        stmt = stmt.where((GovernmentRule.state_code == state_code) | (GovernmentRule.state_code.is_(None)))
    if authority:
        stmt = stmt.where(GovernmentRule.issuing_authority.ilike(f"%{authority}%"))
    if notification_number:
        stmt = stmt.where(GovernmentRule.notification_number.ilike(f"%{notification_number}%"))
    if effective_on:
        stmt = stmt.where(GovernmentRule.effective_start_date <= effective_on).where(
            (GovernmentRule.effective_end_date.is_(None)) | (GovernmentRule.effective_end_date >= effective_on)
        )

    rules = list(db.scalars(stmt).all())
    if not query.strip():
        return [(r, 1.0) for r in rules[:limit]]

    q_tokens = set(_tokenize(query))
    q_low = query.lower().strip()

    emb_by_rule: dict[str, list[float]] = {}
    if query_embedding:
        embs = db.scalars(select(DocumentEmbedding).where(DocumentEmbedding.embedding_json.is_not(None))).all()
        for e in embs:
            if e.rule_id and e.embedding_json:
                emb_by_rule[e.rule_id] = e.embedding_json

    scored: list[tuple[GovernmentRule, float]] = []
    for r in rules:
        corpus = " ".join(
            [
                r.code,
                r.title,
                r.summary_en,
                r.summary_hi or "",
                r.notification_number or "",
                r.issuing_authority,
                r.relevant_section or "",
                r.category,
                " ".join(r.hsn_sac_prefixes or []),
                r.conditions_text or "",
            ]
        )
        c_low = corpus.lower()
        c_tokens = _tokenize(corpus)
        overlap = sum(1 for t in q_tokens if t in c_tokens)
        score = overlap / max(1, len(q_tokens))
        if q_low in c_low:
            score += 0.6
        if r.notification_number and q_low in r.notification_number.lower():
            score += 0.8
        if r.hsn_sac_prefixes and any(p in q_low for p in r.hsn_sac_prefixes):
            score += 0.7
        if query_embedding and r.id in emb_by_rule:
            score = 0.55 * score + 0.45 * max(0.0, _cosine(query_embedding, emb_by_rule[r.id]))

        if score > 0.0:
            scored.append((r, round(score, 4)))

    scored.sort(key=lambda pair: pair[1], reverse=True)
    return scored[:limit]
