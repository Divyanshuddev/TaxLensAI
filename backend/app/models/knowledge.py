from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class GovernmentSource(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "government_sources"

    slug: Mapped[str] = mapped_column(String(80), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    authority: Mapped[str] = mapped_column(String(255), nullable=False)
    base_url: Mapped[str] = mapped_column(String(500), nullable=False)
    source_type: Mapped[str] = mapped_column(
        String(40), default="portal", nullable=False
    )  # portal | api | pdf_archive | state_portal
    jurisdiction: Mapped[str] = mapped_column(String(80), default="India (Central)", nullable=False)
    categories: Mapped[list | None] = mapped_column(JSON, nullable=True)
    sync_mode: Mapped[str] = mapped_column(
        String(40), default="manual_assisted", nullable=False
    )  # automated_feed | manual_assisted | api
    sync_enabled: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_sync_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)


class GovernmentDocument(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "government_documents"
    __table_args__ = (Index("ix_gov_docs_hash", "document_hash"),)

    source_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("government_sources.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    notification_number: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    official_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    document_type: Mapped[str] = mapped_column(
        String(40), default="notification", nullable=False
    )  # notification | circular | act | rule | amendment | tariff | order | advisory
    publication_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    content_text: Mapped[str] = mapped_column(Text, nullable=False)
    document_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    review_status: Mapped[str] = mapped_column(
        String(32), default="pending_review", nullable=False
    )  # approved | pending_review | archived


class GovernmentRule(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "government_rules"
    __table_args__ = (
        Index("ix_gov_rules_category_active", "category", "is_active"),
        Index("ix_gov_rules_notification", "notification_number"),
    )

    code: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    source_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("government_sources.id", ondelete="SET NULL"), nullable=True
    )
    document_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("government_documents.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    summary_en: Mapped[str] = mapped_column(Text, nullable=False)
    summary_hi: Mapped[str | None] = mapped_column(Text, nullable=True)
    official_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    issuing_authority: Mapped[str] = mapped_column(String(255), nullable=False)
    notification_number: Mapped[str | None] = mapped_column(String(160), nullable=True)
    relevant_section: Mapped[str | None] = mapped_column(String(255), nullable=True)
    publication_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    effective_start_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    effective_end_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    jurisdiction: Mapped[str] = mapped_column(String(100), default="ALL_INDIA", nullable=False)
    state_code: Mapped[str | None] = mapped_column(String(4), nullable=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    hsn_sac_prefixes: Mapped[list | None] = mapped_column(JSON, nullable=True)
    rule_type: Mapped[str] = mapped_column(
        String(40), default="gst_rate", nullable=False
    )  # gst_rate | exemption | charge_restriction | mrp_rule | tariff | advisory
    tax_rate_percent: Mapped[Decimal | None] = mapped_column(Numeric(7, 4), nullable=True)
    cess_rate_percent: Mapped[Decimal | None] = mapped_column(Numeric(7, 4), nullable=True)
    conditions_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    exceptions_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    document_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    last_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    supersedes_rule_code: Mapped[str | None] = mapped_column(String(100), nullable=True)
    supersession_status: Mapped[str] = mapped_column(
        String(32), default="active", nullable=False
    )  # active | superseded | amended | draft
    review_status: Mapped[str] = mapped_column(
        String(32), default="approved", nullable=False, index=True
    )  # approved | pending_review | rejected | archived
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    current_version: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    versions: Mapped[list["RuleVersion"]] = relationship(
        back_populates="rule", cascade="all, delete-orphan", order_by="RuleVersion.version_number.desc()"
    )
    conditions: Mapped[list["RuleCondition"]] = relationship(
        back_populates="rule", cascade="all, delete-orphan"
    )


class RuleVersion(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "rule_versions"
    __table_args__ = (UniqueConstraint("rule_id", "version_number", name="uq_rule_version"),)

    rule_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("government_rules.id", ondelete="CASCADE"), index=True, nullable=False
    )
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    snapshot_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    change_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    approved_by: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    rule: Mapped["GovernmentRule"] = relationship(back_populates="versions")


class RuleCondition(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "rule_conditions"

    rule_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("government_rules.id", ondelete="CASCADE"), index=True, nullable=False
    )
    condition_key: Mapped[str] = mapped_column(String(80), nullable=False)
    operator: Mapped[str] = mapped_column(String(20), nullable=False)  # eq | neq | gt | gte | lt | lte | in | contains
    value_json: Mapped[dict | list | str | int | float | bool | None] = mapped_column(JSON, nullable=True)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)

    rule: Mapped["GovernmentRule"] = relationship(back_populates="conditions")


class DocumentEmbedding(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "document_embeddings"
    __table_args__ = (Index("ix_doc_embeddings_rule", "rule_id"),)

    rule_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("government_rules.id", ondelete="CASCADE"), nullable=True
    )
    government_document_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("government_documents.id", ondelete="CASCADE"), nullable=True
    )
    chunk_text: Mapped[str] = mapped_column(Text, nullable=False)
    chunk_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    embedding_model: Mapped[str] = mapped_column(String(120), nullable=False)
    embedding_json: Mapped[list | None] = mapped_column(JSON, nullable=True)  # Portable vector; pgvector index used in Postgres migrations
    metadata_json: Mapped[dict | None] = mapped_column(JSON, nullable=True)


class RuleBookmark(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "rule_bookmarks"
    __table_args__ = (UniqueConstraint("user_id", "rule_id", name="uq_user_rule_bookmark"),)

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    rule_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("government_rules.id", ondelete="CASCADE"), index=True, nullable=False
    )
