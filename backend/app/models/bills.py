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
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Merchant(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "merchants"
    __table_args__ = (Index("ix_merchants_gstin_name", "gstin", "name"),)

    owner_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    workspace_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="SET NULL"), index=True, nullable=True
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    legal_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    gstin: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)
    category: Mapped[str | None] = mapped_column(String(64), nullable=True)
    address: Mapped[str | None] = mapped_column(Text, nullable=True)
    state: Mapped[str | None] = mapped_column(String(80), nullable=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    phone: Mapped[str | None] = mapped_column(String(40), nullable=True)


class Bill(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "bills"
    __table_args__ = (
        Index("ix_bills_user_date", "user_id", "invoice_date"),
        Index("ix_bills_workspace_status", "workspace_id", "status"),
    )

    user_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False
    )
    workspace_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("workspaces.id", ondelete="SET NULL"), index=True, nullable=True
    )
    merchant_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("merchants.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(64), default="unknown", nullable=False, index=True)
    category_confidence: Mapped[Decimal | None] = mapped_column(Numeric(5, 4), nullable=True)
    category_user_override: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    merchant_name: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    merchant_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    merchant_gstin: Mapped[str | None] = mapped_column(String(20), nullable=True, index=True)
    invoice_number: Mapped[str | None] = mapped_column(String(120), nullable=True, index=True)
    invoice_date: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    billing_period_start: Mapped[date | None] = mapped_column(Date, nullable=True)
    billing_period_end: Mapped[date | None] = mapped_column(Date, nullable=True)
    transaction_state: Mapped[str | None] = mapped_column(String(80), nullable=True)
    place_of_supply: Mapped[str | None] = mapped_column(String(80), nullable=True)
    transaction_location: Mapped[str | None] = mapped_column(String(255), nullable=True)
    customer_info: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    payment_method: Mapped[str | None] = mapped_column(String(64), nullable=True)
    currency: Mapped[str] = mapped_column(String(10), default="INR", nullable=False)
    is_tax_inclusive: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_inter_state: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    is_specified_premises: Mapped[bool | None] = mapped_column(Boolean, nullable=True)

    # Financial totals (Decimal / Numeric)
    subtotal: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    discount_total: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    taxable_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    cgst_total: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    sgst_total: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    utgst_total: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    igst_total: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    cess_total: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    service_charge: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    convenience_fee: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    delivery_charge: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    packaging_charge: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    government_duties: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    additional_charges: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    rounding_adjustment: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    grand_total: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    amount_paid: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)

    status: Mapped[str] = mapped_column(
        String(40), default="uploaded", nullable=False, index=True
    )  # uploaded | processing | needs_review | analyzed | failed | cancelled
    approval_status: Mapped[str] = mapped_column(
        String(30), default="pending", nullable=False
    )  # pending | approved | flagged | rejected
    duplicate_of_bill_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("bills.id", ondelete="SET NULL"), nullable=True
    )
    batch_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    allow_external_ai: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    documents: Mapped[list["BillDocument"]] = relationship(
        back_populates="bill", cascade="all, delete-orphan"
    )
    items: Mapped[list["BillItem"]] = relationship(
        back_populates="bill", cascade="all, delete-orphan", order_by="BillItem.line_order"
    )
    extracted_fields: Mapped[list["ExtractedField"]] = relationship(
        back_populates="bill", cascade="all, delete-orphan"
    )
    tax_components: Mapped[list["TaxComponent"]] = relationship(
        back_populates="bill", cascade="all, delete-orphan"
    )


class BillDocument(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "bill_documents"
    __table_args__ = (Index("ix_bill_documents_sha256", "sha256_hash"),)

    bill_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("bills.id", ondelete="CASCADE"), index=True, nullable=False
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_key: Mapped[str] = mapped_column(String(500), nullable=False)
    storage_backend: Mapped[str] = mapped_column(String(20), default="local", nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    sha256_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    page_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    blur_score: Mapped[Decimal | None] = mapped_column(Numeric(10, 2), nullable=True)
    is_blurry: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    raw_ocr_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    ocr_engine_used: Mapped[str | None] = mapped_column(String(64), nullable=True)
    preprocessing_metadata: Mapped[dict | None] = mapped_column(JSON, nullable=True)

    bill: Mapped["Bill"] = relationship(back_populates="documents")


class BillItem(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "bill_items"

    bill_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("bills.id", ondelete="CASCADE"), index=True, nullable=False
    )
    line_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    name: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    item_type: Mapped[str] = mapped_column(
        String(40), default="goods_or_service", nullable=False
    )  # goods | service | fee | charge | discount | room_rent | medicine | goods_or_service
    quantity: Mapped[Decimal] = mapped_column(Numeric(14, 4), default=Decimal("1"), nullable=False)
    unit: Mapped[str | None] = mapped_column(String(32), nullable=True)
    unit_price: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    mrp: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    discount_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"), nullable=False)
    taxable_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    hsn_code: Mapped[str | None] = mapped_column(String(16), nullable=True, index=True)
    sac_code: Mapped[str | None] = mapped_column(String(16), nullable=True, index=True)
    declared_gst_rate: Mapped[Decimal | None] = mapped_column(Numeric(7, 4), nullable=True)
    cgst_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    sgst_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    utgst_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    igst_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    cess_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    line_total: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    confidence: Mapped[Decimal | None] = mapped_column(Numeric(5, 4), nullable=True)
    page_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    bbox: Mapped[dict | None] = mapped_column(JSON, nullable=True)  # {x,y,w,h,norm}
    manually_corrected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    bill: Mapped["Bill"] = relationship(back_populates="items")


class ExtractedField(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "extracted_fields"
    __table_args__ = (Index("ix_extracted_fields_bill_key", "bill_id", "field_name"),)

    bill_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("bills.id", ondelete="CASCADE"), index=True, nullable=False
    )
    field_name: Mapped[str] = mapped_column(String(100), nullable=False)
    original_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    normalized_value: Mapped[str | None] = mapped_column(Text, nullable=True)
    confidence: Mapped[Decimal] = mapped_column(Numeric(5, 4), default=Decimal("0"), nullable=False)
    page_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    bbox: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    extraction_method: Mapped[str] = mapped_column(String(64), default="parser", nullable=False)
    manually_corrected: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    needs_confirmation: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    bill: Mapped["Bill"] = relationship(back_populates="extracted_fields")


class TaxComponent(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    __tablename__ = "tax_components"

    bill_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("bills.id", ondelete="CASCADE"), index=True, nullable=False
    )
    bill_item_id: Mapped[str | None] = mapped_column(
        String(36), ForeignKey("bill_items.id", ondelete="CASCADE"), nullable=True
    )
    tax_type: Mapped[str] = mapped_column(
        String(32), nullable=False
    )  # CGST | SGST | UTGST | IGST | CESS | DUTY | OTHER
    rate_percent: Mapped[Decimal | None] = mapped_column(Numeric(7, 4), nullable=True)
    taxable_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    tax_amount: Mapped[Decimal] = mapped_column(Numeric(14, 2), default=Decimal("0"), nullable=False)
    expected_rate_percent: Mapped[Decimal | None] = mapped_column(Numeric(7, 4), nullable=True)
    expected_tax_amount: Mapped[Decimal | None] = mapped_column(Numeric(14, 2), nullable=True)
    source: Mapped[str] = mapped_column(String(32), default="actual", nullable=False)

    bill: Mapped["Bill"] = relationship(back_populates="tax_components")
