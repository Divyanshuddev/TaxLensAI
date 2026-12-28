from datetime import date
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, Field


class GstLineInput(BaseModel):
    name: str = "Item"
    quantity: Decimal = Field(default=Decimal("1"), gt=0)
    unit_price: Decimal = Field(ge=0)
    discount_amount: Decimal = Field(default=Decimal("0"), ge=0)
    gst_rate_percent: Decimal = Field(ge=0, le=100)
    cess_rate_percent: Decimal = Field(default=Decimal("0"), ge=0, le=100)
    is_tax_inclusive: bool = False
    hsn_or_sac: str | None = None
    rate_source: str = "manual"  # manual | government_rule
    rule_code: str | None = None


class GstCalculateRequest(BaseModel):
    items: list[GstLineInput] = Field(min_length=1)
    is_inter_state: bool = False
    is_union_territory: bool = False
    round_total: bool = True
    rounding_mode: str = "ROUND_HALF_UP"


class GstLineResult(BaseModel):
    name: str
    gross_amount: Decimal
    discount_amount: Decimal
    taxable_value: Decimal
    gst_rate_percent: Decimal
    cess_rate_percent: Decimal
    cgst_amount: Decimal
    sgst_amount: Decimal
    utgst_amount: Decimal
    igst_amount: Decimal
    cess_amount: Decimal
    total_tax: Decimal
    line_total: Decimal
    rate_source: str
    rule_code: str | None = None
    steps: list[dict[str, Any]]


class GstCalculateResponse(BaseModel):
    items: list[GstLineResult]
    subtotal_taxable: Decimal
    discount_total: Decimal
    cgst_total: Decimal
    sgst_total: Decimal
    utgst_total: Decimal
    igst_total: Decimal
    cess_total: Decimal
    total_tax: Decimal
    unrounded_total: Decimal
    rounding_adjustment: Decimal
    grand_total: Decimal
    rounding_mode: str
    is_inter_state: bool
    is_union_territory: bool
    has_manual_rates: bool
    engine_version: str = "1.0.0"


class TaxVerifyRequest(BaseModel):
    category: str
    invoice_date: date | None = None
    transaction_state: str | None = None
    is_inter_state: bool = False
    is_tax_inclusive: bool = False
    is_specified_premises: bool | None = None
    items: list[GstLineInput] = Field(min_length=1)
    charged_cgst: Decimal = Decimal("0")
    charged_sgst: Decimal = Decimal("0")
    charged_utgst: Decimal = Decimal("0")
    charged_igst: Decimal = Decimal("0")
    charged_cess: Decimal = Decimal("0")
    service_charge: Decimal = Decimal("0")
    grand_total: Decimal | None = None


class GstinRequest(BaseModel):
    gstin: str = Field(min_length=1, max_length=32)
    merchant_name: str | None = None
    bill_id: str | None = None


class GstinResponse(BaseModel):
    gstin: str
    format_valid: bool
    checksum_valid: bool
    expected_checksum: str | None = None
    provided_checksum: str | None = None
    state_code: str | None = None
    state_name: str | None = None
    pan_extracted: str | None = None
    pan_valid: bool
    entity_type_hint: str | None = None
    registration_entity_number: str | None = None
    verification_status: str
    status_label: str
    explanation: str
    official_verification_url: str = "https://services.gst.gov.in/services/searchtp"
    legal_name_from_registry: str | None = None
    registration_status_from_registry: str | None = None
    merchant_name_match: bool | None = None
    provider_used: str | None = None
    errors: list[str] = Field(default_factory=list)
