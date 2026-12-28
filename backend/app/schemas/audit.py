from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field


class AgentExtractedItem(BaseModel):
    name: str
    item_type: str = "goods_or_service"
    quantity: Decimal = Decimal("1")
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
    confidence: float = 0.7
    page_number: int = 1
    bbox: dict[str, Any] | None = None


class DocumentIntelligenceOutput(BaseModel):
    raw_text_length: int
    ocr_engine: str
    merchant_name: str | None = None
    merchant_address: str | None = None
    merchant_gstin: str | None = None
    invoice_number: str | None = None
    invoice_date: str | None = None
    transaction_state: str | None = None
    payment_method: str | None = None
    is_tax_inclusive: bool = False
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
    items: list[AgentExtractedItem] = Field(default_factory=list)
    missing_fields: list[str] = Field(default_factory=list)
    low_confidence_fields: list[str] = Field(default_factory=list)


class ClassificationOutput(BaseModel):
    category: str
    confidence: float
    merchant_type: str | None = None
    jurisdiction: str
    verification_modules: list[str] = Field(default_factory=list)
    coverage_status: str
    rationale: str


class TaxRuleMatch(BaseModel):
    rule_id: str
    code: str
    title: str
    notification_number: str | None = None
    issuing_authority: str
    official_url: str
    effective_start_date: str
    effective_end_date: str | None = None
    rule_type: str
    tax_rate_percent: Decimal | None = None
    cess_rate_percent: Decimal | None = None
    conditions_text: str | None = None
    exceptions_text: str | None = None
    supersession_status: str
    summary_en: str
    summary_hi: str | None = None


class TaxResearchOutput(BaseModel):
    applicable_rules: list[TaxRuleMatch] = Field(default_factory=list)
    conflicting_rules: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class RegulationResearchOutput(BaseModel):
    consumer_rules: list[TaxRuleMatch] = Field(default_factory=list)
    additional_charges_to_review: list[str] = Field(default_factory=list)
    notes: list[str] = Field(default_factory=list)


class ProposedFinding(BaseModel):
    bill_item_index: int | None = None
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
    calculation_steps: list[dict[str, Any]] = Field(default_factory=list)
    recommended_action: str | None = None
    evidence_rule_codes: list[str] = Field(default_factory=list)


class EvidenceValidationOutput(BaseModel):
    validated_findings: list[ProposedFinding] = Field(default_factory=list)
    downgraded_count: int = 0
    warnings: list[str] = Field(default_factory=list)


class FinalReportOutput(BaseModel):
    compliance_assessment: str
    evidence_coverage_percent: Decimal
    confirmed_discrepancy: Decimal
    potential_discrepancy: Decimal
    summary_en: str
    summary_hi: str
    recommended_next_steps: list[str]
    limitations: list[str]
