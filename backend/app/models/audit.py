from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class AnalysisJob(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "analysis_jobs"
    __table_args__ = (Index("ix_analysis_jobs_user_status", "user_id", "status"),)

    bill_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("bills.id", ondelete="CASCADE"), index=True, nullable=False
    )
    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(32), default="queued", nullable=False, index=True
    )  # queued | running | completed | failed | cancelled
    current_stage: Mapped[str] = mapped_column(String(80), default="queued", nullable=False)
    stage_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    total_stages: Mapped[int] = mapped_column(Integer, default=10, nullable=False)
    progress_percent: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    stage_history: Mapped[list | None] = mapped_column(JSON, nullable=True)
    cancel_requested: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    ai_provider_used: Mapped[str | None] = mapped_column(String(64), nullable=True)
    tokens_used: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    estimated_cost_usd: Mapped[Decimal] = mapped_column(
        Numeric(10, 6), default=Decimal("0"), nullable=False
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class AuditResult(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "audit_results"

    bill_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("bills.id", ondelete="CASCADE"), index=True, nullable=False
    )
    job_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("analysis_jobs.id", ondelete="SET NULL"), nullable=True
    )
    version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    amount_paid: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    expected_payable: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    actual_tax_total: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    expected_tax_total: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    confirmed_discrepancy: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), default=Decimal("0"), nullable=False
    )
    potential_discrepancy: Mapped[Decimal] = mapped_column(
        Numeric(14, 2), default=Decimal("0"), nullable=False
    )
    total_findings: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    evidence_coverage_percent: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), default=Decimal("0"), nullable=False
    )
    compliance_assessment: Mapped[str] = mapped_column(
        String(64), default="unable_to_verify", nullable=False
    )  # verified_clean | minor_review | discrepancies_found | unable_to_verify | insufficient_data
    summary_en: Mapped[str] = mapped_column(Text, default="", nullable=False)
    summary_hi: Mapped[str | None] = mapped_column(Text, nullable=True)
    recommended_next_steps: Mapped[list | None] = mapped_column(JSON, nullable=True)
    limitations: Mapped[list | None] = mapped_column(JSON, nullable=True)
    category_coverage_status: Mapped[str] = mapped_column(String(40), default="partial", nullable=False)
    ai_mode: Mapped[str] = mapped_column(
        String(40), default="deterministic_only", nullable=False
    )  # langgraph_ai | deterministic_only

    findings: Mapped[list["AuditFinding"]] = relationship(
        back_populates="audit_result", cascade="all, delete-orphan"
    )
    calculations: Mapped[list["CalculationRecord"]] = relationship(
        back_populates="audit_result", cascade="all, delete-orphan"
    )


class AuditFinding(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "audit_findings"

    audit_result_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("audit_results.id", ondelete="CASCADE"), index=True, nullable=False
    )
    bill_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("bills.id", ondelete="CASCADE"), index=True, nullable=False
    )
    bill_item_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("bill_items.id", ondelete="SET NULL"), nullable=True
    )
    finding_code: Mapped[str] = mapped_column(String(80), nullable=False)
    finding_type: Mapped[str] = mapped_column(
        String(64), nullable=False
    )  # tax_mismatch | arithmetic_error | duplicate_item | duplicate_gst | service_charge | mrp_check | rounding | fee_review | gstin_check | missing_info | rule_conflict | verified_ok
    status: Mapped[str] = mapped_column(
        String(48), nullable=False, index=True
    )  # verified_correct | confirmed_calculation_error | potential_regulatory_violation | requires_additional_information | requires_professional_review | unable_to_verify
    severity: Mapped[str] = mapped_column(
        String(20), default="info", nullable=False
    )  # info | low | medium | high
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    explanation_en: Mapped[str] = mapped_column(Text, nullable=False)
    explanation_hi: Mapped[str | None] = mapped_column(Text, nullable=True)
    actual_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    expected_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    discrepancy_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    bbox: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    calculation_steps: Mapped[list | None] = mapped_column(JSON, nullable=True)
    recommended_action: Mapped[str | None] = mapped_column(Text, nullable=True)

    audit_result: Mapped["AuditResult"] = relationship(back_populates="findings")
    evidence: Mapped[list["EvidenceReference"]] = relationship(
        back_populates="finding", cascade="all, delete-orphan"
    )


class CalculationRecord(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "calculation_records"

    audit_result_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("audit_results.id", ondelete="CASCADE"), index=True, nullable=True
    )
    bill_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("bills.id", ondelete="CASCADE"), index=True, nullable=True
    )
    engine_version: Mapped[str] = mapped_column(String(32), default="1.0.0", nullable=False)
    formula_name: Mapped[str] = mapped_column(String(120), nullable=False)
    inputs_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    outputs_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    steps_json: Mapped[list] = mapped_column(JSON, nullable=False)
    rounding_mode: Mapped[str] = mapped_column(String(32), default="ROUND_HALF_UP", nullable=False)

    audit_result: Mapped["AuditResult | None"] = relationship(back_populates="calculations")


class EvidenceReference(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "evidence_references"

    finding_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("audit_findings.id", ondelete="CASCADE"), index=True, nullable=False
    )
    rule_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("government_rules.id", ondelete="SET NULL"), nullable=True
    )
    rule_version_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("rule_versions.id", ondelete="SET NULL"), nullable=True
    )
    source_title: Mapped[str] = mapped_column(String(500), nullable=False)
    notification_number: Mapped[str | None] = mapped_column(String(160), nullable=True)
    issuing_authority: Mapped[str | None] = mapped_column(String(255), nullable=True)
    official_url: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    effective_from: Mapped[str | None] = mapped_column(String(32), nullable=True)
    effective_to: Mapped[str | None] = mapped_column(String(32), nullable=True)
    excerpt: Mapped[str | None] = mapped_column(Text, nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(40), default="verified_reference", nullable=False
    )  # verified_reference | superseded_warning | conflict_detected | unverified

    finding: Mapped["AuditFinding"] = relationship(back_populates="evidence")


class GstinVerification(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "gstin_verifications"

    user_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), index=True, nullable=True
    )
    bill_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("bills.id", ondelete="SET NULL"), nullable=True
    )
    gstin: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    format_valid: Mapped[bool] = mapped_column(Boolean, nullable=False)
    checksum_valid: Mapped[bool] = mapped_column(Boolean, nullable=False)
    state_code: Mapped[str | None] = mapped_column(String(4), nullable=True)
    state_name: Mapped[str | None] = mapped_column(String(100), nullable=True)
    pan_extracted: Mapped[str | None] = mapped_column(String(12), nullable=True)
    pan_valid: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    entity_type_hint: Mapped[str | None] = mapped_column(String(100), nullable=True)
    verification_status: Mapped[str] = mapped_column(
        String(48), nullable=False
    )  # invalid_gstin | checksum_valid_unverified_registration | registration_verified | registration_unavailable
    legal_name_from_registry: Mapped[str | None] = mapped_column(String(255), nullable=True)
    registration_status_from_registry: Mapped[str | None] = mapped_column(String(64), nullable=True)
    merchant_name_match: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    provider_used: Mapped[str | None] = mapped_column(String(64), nullable=True)
    raw_response: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
