from datetime import date, datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class BillItemIn(BaseModel):
    id: str | None = None
    line_order: int = 0
    name: str = Field(min_length=1, max_length=500)
    description: str | None = None
    item_type: str = "goods_or_service"
    quantity: Decimal = Decimal("1")
    unit: str | None = None
    unit_price: Decimal | None = None
    mrp: Decimal | None = None
    discount_amount: Decimal = Decimal("0")
    taxable_value: Decimal | None = None
    hsn_code: str | None = None
    sac_code: str | None = None
    declared_gst_rate: Decimal | None = None
    cgst_amount: Decimal | None = None
    sgst_amount: Decimal | None = None
    utgst_amount: Decimal | None = None
    igst_amount: Decimal | None = None
    cess_amount: Decimal | None = None
    line_total: Decimal | None = None
    manually_corrected: bool = True


class BillItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    line_order: int
    name: str
    description: str | None = None
    item_type: str
    quantity: Decimal
    unit: str | None = None
    unit_price: Decimal | None = None
    mrp: Decimal | None = None
    discount_amount: Decimal
    taxable_value: Decimal | None = None
    hsn_code: str | None = None
    sac_code: str | None = None
    declared_gst_rate: Decimal | None = None
    cgst_amount: Decimal | None = None
    sgst_amount: Decimal | None = None
    utgst_amount: Decimal | None = None
    igst_amount: Decimal | None = None
    cess_amount: Decimal | None = None
    line_total: Decimal | None = None
    confidence: Decimal | None = None
    page_number: int | None = None
    bbox: dict[str, Any] | None = None
    manually_corrected: bool


class ExtractedFieldOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    field_name: str
    original_text: str | None = None
    normalized_value: str | None = None
    confidence: Decimal
    page_number: int
    bbox: dict[str, Any] | None = None
    extraction_method: str
    manually_corrected: bool
    needs_confirmation: bool


class BillDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    original_filename: str
    content_type: str
    file_size_bytes: int
    sha256_hash: str
    page_count: int
    blur_score: Decimal | None = None
    is_blurry: bool
    ocr_engine_used: str | None = None
    preprocessing_metadata: dict[str, Any] | None = None
    signed_url: str | None = None


class TaxComponentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    bill_item_id: str | None = None
    tax_type: str
    rate_percent: Decimal | None = None
    taxable_amount: Decimal | None = None
    tax_amount: Decimal
    expected_rate_percent: Decimal | None = None
    expected_tax_amount: Decimal | None = None
    source: str


class EvidenceReferenceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    rule_id: str | None = None
    rule_version_id: str | None = None
    source_title: str
    notification_number: str | None = None
    issuing_authority: str | None = None
    official_url: str | None = None
    effective_from: str | None = None
    effective_to: str | None = None
    excerpt: str | None = None
    verification_status: str


class AuditFindingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    bill_item_id: str | None = None
    finding_code: str
    finding_type: str
    status: str
    severity: str
    title: str
    explanation_en: str
    explanation_hi: str | None = None
    actual_amount: Decimal | None = None
    expected_amount: Decimal | None = None
    discrepancy_amount: Decimal | None = None
    page_number: int | None = None
    bbox: dict[str, Any] | None = None
    calculation_steps: list[dict[str, Any]] | None = None
    recommended_action: str | None = None
    evidence: list[EvidenceReferenceOut] = []


class AuditResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    bill_id: str
    job_id: str | None = None
    version: int
    amount_paid: Decimal | None = None
    expected_payable: Decimal | None = None
    actual_tax_total: Decimal | None = None
    expected_tax_total: Decimal | None = None
    confirmed_discrepancy: Decimal
    potential_discrepancy: Decimal
    total_findings: int
    evidence_coverage_percent: Decimal
    compliance_assessment: str
    summary_en: str
    summary_hi: str | None = None
    recommended_next_steps: list[str] | None = None
    limitations: list[str] | None = None
    category_coverage_status: str
    ai_mode: str
    created_at: datetime
    findings: list[AuditFindingOut] = []


class BillSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    category: str
    category_confidence: Decimal | None = None
    category_user_override: bool
    merchant_name: str | None = None
    merchant_gstin: str | None = None
    invoice_number: str | None = None
    invoice_date: date | None = None
    transaction_state: str | None = None
    grand_total: Decimal | None = None
    amount_paid: Decimal | None = None
    status: str
    approval_status: str
    duplicate_of_bill_id: str | None = None
    created_at: datetime
    updated_at: datetime
    latest_assessment: str | None = None
    confirmed_discrepancy: Decimal | None = None
    potential_discrepancy: Decimal | None = None
    evidence_coverage_percent: Decimal | None = None


class BillDetailOut(BillSummaryOut):
    merchant_address: str | None = None
    billing_period_start: date | None = None
    billing_period_end: date | None = None
    place_of_supply: str | None = None
    transaction_location: str | None = None
    customer_info: dict[str, Any] | None = None
    payment_method: str | None = None
    currency: str = "INR"
    is_tax_inclusive: bool = False
    is_inter_state: bool | None = None
    is_specified_premises: bool | None = None
    subtotal: Decimal | None = None
    discount_total: Decimal | None = None
    taxable_value: Decimal | None = None
    cgst_total: Decimal | None = None
    sgst_total: Decimal | None = None
    utgst_total: Decimal | None = None
    igst_total: Decimal | None = None
    cess_total: Decimal | None = None
    service_charge: Decimal | None = None
    convenience_fee: Decimal | None = None
    delivery_charge: Decimal | None = None
    packaging_charge: Decimal | None = None
    government_duties: Decimal | None = None
    additional_charges: Decimal | None = None
    rounding_adjustment: Decimal | None = None
    allow_external_ai: bool = False
    notes: str | None = None
    batch_id: str | None = None
    documents: list[BillDocumentOut] = []
    items: list[BillItemOut] = []
    extracted_fields: list[ExtractedFieldOut] = []
    tax_components: list[TaxComponentOut] = []
    latest_audit: AuditResultOut | None = None
    latest_job_id: str | None = None
    gstin_check: dict[str, Any] | None = None


class BillPatchRequest(BaseModel):
    title: str | None = Field(default=None, max_length=255)
    category: str | None = Field(default=None, max_length=64)
    category_user_override: bool | None = None
    merchant_name: str | None = Field(default=None, max_length=255)
    merchant_address: str | None = None
    merchant_gstin: str | None = Field(default=None, max_length=20)
    invoice_number: str | None = Field(default=None, max_length=120)
    invoice_date: date | None = None
    billing_period_start: date | None = None
    billing_period_end: date | None = None
    transaction_state: str | None = None
    place_of_supply: str | None = None
    transaction_location: str | None = None
    payment_method: str | None = None
    is_tax_inclusive: bool | None = None
    is_inter_state: bool | None = None
    is_specified_premises: bool | None = None
    subtotal: Decimal | None = None
    discount_total: Decimal | None = None
    taxable_value: Decimal | None = None
    cgst_total: Decimal | None = None
    sgst_total: Decimal | None = None
    utgst_total: Decimal | None = None
    igst_total: Decimal | None = None
    cess_total: Decimal | None = None
    service_charge: Decimal | None = None
    convenience_fee: Decimal | None = None
    delivery_charge: Decimal | None = None
    packaging_charge: Decimal | None = None
    government_duties: Decimal | None = None
    additional_charges: Decimal | None = None
    rounding_adjustment: Decimal | None = None
    grand_total: Decimal | None = None
    amount_paid: Decimal | None = None
    allow_external_ai: bool | None = None
    approval_status: str | None = None
    notes: str | None = None
    items: list[BillItemIn] | None = None
    field_corrections: dict[str, str] | None = None


class AnalyzeRequest(BaseModel):
    allow_external_ai: bool = False
    language: str = "en"


class AnalysisJobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    bill_id: str
    status: str
    current_stage: str
    stage_index: int
    total_stages: int
    progress_percent: int
    stage_history: list[dict[str, Any]] | None = None
    error_message: str | None = None
    ai_provider_used: str | None = None
    tokens_used: int = 0
    estimated_cost_usd: Decimal = Decimal("0")
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime
