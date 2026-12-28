import hashlib
import json
import logging
from datetime import date
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password, utcnow
from app.models.auth import User, UserProfile, Workspace, WorkspaceMember
from app.models.knowledge import (
    DocumentEmbedding,
    GovernmentRule,
    GovernmentSource,
    RuleCondition,
    RuleVersion,
)
from app.models.platform import ProviderConfiguration, Subscription

logger = logging.getLogger(__name__)


def _kb_root() -> Path:
    candidates = [
        Path(__file__).resolve().parents[3] / "knowledge-base",
        Path.cwd() / "knowledge-base",
        Path.cwd().parent / "knowledge-base",
    ]
    for path in candidates:
        if path.exists():
            return path
    return candidates[0]


def _sha256_json(data: dict) -> str:
    return hashlib.sha256(json.dumps(data, sort_keys=True, default=str).encode("utf-8")).hexdigest()


def seed_baseline_data(db: Session) -> dict[str, int]:
    """Idempotently load official government sources, baseline rules, and default provider metadata."""
    kb = _kb_root()
    counts = {"sources": 0, "rules": 0, "providers": 0, "admin": 0}

    sources_path = kb / "sources" / "official_sources.json"
    source_map: dict[str, GovernmentSource] = {}
    if sources_path.exists():
        raw_sources = json.loads(sources_path.read_text(encoding="utf-8"))
        for item in raw_sources:
            existing = db.scalar(select(GovernmentSource).where(GovernmentSource.slug == item["slug"]))
            if not existing:
                src = GovernmentSource(
                    slug=item["slug"],
                    name=item["name"],
                    authority=item["authority"],
                    base_url=item["base_url"],
                    source_type=item.get("source_type", "portal"),
                    jurisdiction=item.get("jurisdiction", "India (Central)"),
                    categories=item.get("categories", []),
                    sync_mode=item.get("sync_mode", "manual_assisted"),
                    sync_enabled=item.get("sync_enabled", False),
                    notes=item.get("notes"),
                )
                db.add(src)
                db.flush()
                source_map[src.slug] = src
                counts["sources"] += 1
            else:
                source_map[existing.slug] = existing

    rules_path = kb / "rules" / "baseline_india_rules.json"
    if rules_path.exists():
        raw_rules = json.loads(rules_path.read_text(encoding="utf-8"))
        for item in raw_rules:
            existing = db.scalar(select(GovernmentRule).where(GovernmentRule.code == item["code"]))
            if existing:
                continue
            src = source_map.get(item.get("source_slug", ""))
            doc_hash = _sha256_json(item)
            rule = GovernmentRule(
                code=item["code"],
                source_id=src.id if src else None,
                title=item["title"],
                summary_en=item["summary_en"],
                summary_hi=item.get("summary_hi"),
                official_url=item["official_url"],
                issuing_authority=item["issuing_authority"],
                notification_number=item.get("notification_number"),
                relevant_section=item.get("relevant_section"),
                publication_date=date.fromisoformat(item["publication_date"]) if item.get("publication_date") else None,
                effective_start_date=date.fromisoformat(item["effective_start_date"]),
                effective_end_date=date.fromisoformat(item["effective_end_date"]) if item.get("effective_end_date") else None,
                jurisdiction=item.get("jurisdiction", "ALL_INDIA"),
                state_code=item.get("state_code"),
                category=item["category"],
                hsn_sac_prefixes=item.get("hsn_sac_prefixes", []),
                rule_type=item.get("rule_type", "gst_rate"),
                tax_rate_percent=Decimal(str(item["tax_rate_percent"])) if item.get("tax_rate_percent") is not None else None,
                cess_rate_percent=Decimal(str(item["cess_rate_percent"])) if item.get("cess_rate_percent") is not None else None,
                conditions_text=item.get("conditions_text"),
                exceptions_text=item.get("exceptions_text"),
                document_hash=doc_hash,
                last_verified_at=utcnow(),
                supersedes_rule_code=item.get("supersedes_rule_code"),
                supersession_status=item.get("supersession_status", "active"),
                review_status="approved",
                is_active=True,
                current_version=1,
            )
            db.add(rule)
            db.flush()

            db.add(
                RuleVersion(
                    rule_id=rule.id,
                    version_number=1,
                    snapshot_json=item,
                    change_summary="Baseline official government rule loaded from knowledge-base.",
                    approved_at=utcnow(),
                )
            )
            for cond in item.get("conditions", []):
                db.add(
                    RuleCondition(
                        rule_id=rule.id,
                        condition_key=cond["condition_key"],
                        operator=cond["operator"],
                        value_json=cond["value_json"],
                        description=cond.get("description"),
                    )
                )
            chunk = f"{rule.title}\n{rule.notification_number or ''}\n{rule.summary_en}\n{rule.conditions_text or ''}"
            db.add(
                DocumentEmbedding(
                    rule_id=rule.id,
                    chunk_text=chunk,
                    chunk_index=0,
                    embedding_model="keyword-index-v1",
                    embedding_json=None,
                    metadata_json={"category": rule.category, "code": rule.code},
                )
            )
            counts["rules"] += 1

    # Seed provider configuration slots (never stores fake API keys!)
    default_providers = [
        ("gemini", "Google Gemini", settings.gemini_model, None, bool(settings.gemini_api_key), 10),
        ("openrouter", "OpenRouter", settings.openrouter_model, settings.openrouter_base_url, bool(settings.openrouter_api_key), 20),
        ("openai_compat", "OpenAI-Compatible Endpoint", settings.openai_compat_model, settings.openai_compat_base_url, bool(settings.openai_compat_api_key and settings.openai_compat_base_url), 30),
        ("local", "Local Model (Ollama/vLLM)", settings.local_llm_model, settings.local_llm_base_url, bool(settings.local_llm_base_url), 40),
        ("gstin_api", "Authorized GSTIN GSP API", None, settings.gstin_api_base_url, bool(settings.gstin_api_key and settings.gstin_api_base_url), 100),
        ("razorpay", f"Razorpay ({settings.razorpay_mode})", None, "https://api.razorpay.com/v1", bool(settings.razorpay_key_id and settings.razorpay_key_secret), 100),
    ]
    for pkey, name, model, base_url, enabled, prio in default_providers:
        existing = db.scalar(select(ProviderConfiguration).where(ProviderConfiguration.provider_key == pkey))
        if not existing:
            db.add(
                ProviderConfiguration(
                    provider_key=pkey,
                    display_name=name,
                    is_enabled=enabled,
                    model_name=model,
                    base_url=base_url,
                    priority=prio,
                )
            )
            counts["providers"] += 1

    # Optional explicit bootstrap admin via env vars only (never hardcoded default password)
    if settings.bootstrap_admin_email and settings.bootstrap_admin_password:
        email = settings.bootstrap_admin_email.lower().strip()
        existing_admin = db.scalar(select(User).where(User.email == email))
        if not existing_admin:
            admin = User(
                email=email,
                password_hash=hash_password(settings.bootstrap_admin_password),
                full_name="TaxLens Administrator",
                role="admin",
                email_verified=True,
                is_active=True,
            )
            db.add(admin)
            db.flush()
            db.add(UserProfile(user_id=admin.id, preferred_language="en"))
            db.add(Subscription(user_id=admin.id, plan_code="business", status="active", monthly_bill_limit=9999))
            ws = Workspace(name="Admin Workspace", slug=f"admin-{admin.id[:8]}", workspace_type="business", owner_id=admin.id)
            db.add(ws)
            db.flush()
            db.add(WorkspaceMember(workspace_id=ws.id, user_id=admin.id, role="owner"))
            counts["admin"] += 1
            logger.info("Bootstrapped admin account from environment variables.")

    db.commit()
    return counts
