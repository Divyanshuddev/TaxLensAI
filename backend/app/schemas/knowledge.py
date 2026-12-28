from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class GovernmentSourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    slug: str
    name: str
    authority: str
    base_url: str
    source_type: str
    jurisdiction: str
    categories: list[str] | None = None
    sync_mode: str
    sync_enabled: bool
    last_synced_at: datetime | None = None
    last_sync_status: str | None = None
    notes: str | None = None


class RuleVersionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    rule_id: str
    version_number: int
    snapshot_json: dict[str, Any]
    change_summary: str | None = None
    approved_by: str | None = None
    approved_at: datetime | None = None
    created_at: datetime


class GovernmentRuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    code: str
    title: str
    summary_en: str
    summary_hi: str | None = None
    official_url: str
    issuing_authority: str
    notification_number: str | None = None
    relevant_section: str | None = None
    publication_date: date | None = None
    effective_start_date: date
    effective_end_date: date | None = None
    jurisdiction: str
    state_code: str | None = None
    category: str
    hsn_sac_prefixes: list[str] | None = None
    rule_type: str
    tax_rate_percent: Decimal | None = None
    cess_rate_percent: Decimal | None = None
    conditions_text: str | None = None
    exceptions_text: str | None = None
    document_hash: str
    last_verified_at: datetime | None = None
    supersedes_rule_code: str | None = None
    supersession_status: str
    review_status: str
    is_active: bool
    current_version: int
    is_bookmarked: bool = False
    freshness_label: str | None = None


class RegulationSearchRequest(BaseModel):
    query: str = ""
    category: str | None = None
    state_code: str | None = None
    authority: str | None = None
    effective_on: date | None = None
    notification_number: str | None = None
    include_superseded: bool = False
    limit: int = Field(default=30, ge=1, le=100)


class RuleCreateRequest(BaseModel):
    code: str = Field(min_length=3, max_length=100)
    title: str = Field(min_length=5, max_length=500)
    summary_en: str = Field(min_length=10)
    summary_hi: str | None = None
    official_url: str = Field(min_length=8, max_length=1000)
    issuing_authority: str = Field(min_length=2, max_length=255)
    notification_number: str | None = None
    relevant_section: str | None = None
    publication_date: date | None = None
    effective_start_date: date
    effective_end_date: date | None = None
    jurisdiction: str = "ALL_INDIA"
    state_code: str | None = None
    category: str
    hsn_sac_prefixes: list[str] = Field(default_factory=list)
    rule_type: str = "gst_rate"
    tax_rate_percent: Decimal | None = None
    cess_rate_percent: Decimal | None = None
    conditions_text: str | None = None
    exceptions_text: str | None = None
    supersedes_rule_code: str | None = None
    change_summary: str | None = None


class RuleReviewAction(BaseModel):
    action: str = Field(pattern="^(approve|reject|archive|disable|enable)$")
    note: str | None = None


class ManualDocumentIngestRequest(BaseModel):
    source_slug: str
    title: str = Field(min_length=4, max_length=500)
    notification_number: str | None = None
    official_url: str = Field(min_length=8, max_length=1000)
    document_type: str = "notification"
    publication_date: date | None = None
    content_text: str = Field(min_length=20)
