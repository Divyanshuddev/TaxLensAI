from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ComplaintGenerateRequest(BaseModel):
    bill_id: str | None = None
    destination: str = Field(
        default="merchant",
        pattern="^(merchant|nch|consumer_commission|gst_grievance|electricity_provider|telecom_provider|ecommerce_marketplace|state_department)$",
    )
    consumer_name: str | None = None
    consumer_email: str | None = None
    consumer_phone: str | None = None
    consumer_address: str | None = None
    additional_notes: str | None = None
    language: str = "en"
    custom_subject: str | None = None
    custom_disputed_amount: Decimal | None = None
    merchant_name: str | None = None
    invoice_number: str | None = None


class ComplaintPatchRequest(BaseModel):
    subject: str | None = Field(default=None, max_length=300)
    body_text: str | None = None
    status: str | None = Field(
        default=None,
        pattern="^(draft|ready|submitted_manually|acknowledged|resolved|closed)$",
    )
    reference_number: str | None = Field(default=None, max_length=120)
    event_note: str | None = None


class ComplaintEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    event_type: str
    status: str | None = None
    note: str | None = None
    created_at: datetime


class ComplaintOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    bill_id: str | None = None
    destination: str
    official_portal_url: str | None = None
    subject: str
    body_text: str
    consumer_details: dict[str, Any] | None = None
    merchant_details: dict[str, Any] | None = None
    disputed_amount: Decimal | None = None
    references_json: list[dict[str, Any]] | None = None
    checklist_json: list[str] | None = None
    status: str
    reference_number: str | None = None
    created_at: datetime
    updated_at: datetime
    events: list[ComplaintEventOut] = []


class AssistantChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)
    conversation_id: str | None = None
    bill_id: str | None = None
    language: str = Field(default="en", pattern="^(en|hi)$")
    allow_external_ai: bool = False


class CompareBillsRequest(BaseModel):
    bill_ids: list[str] = Field(min_length=2, max_length=10)


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    role: str
    content: str
    citations_json: list[dict[str, Any]] | None = None
    provider_used: str | None = None
    tokens_used: int | None = None
    created_at: datetime


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    bill_id: str | None = None
    title: str
    language: str
    created_at: datetime
    updated_at: datetime
    messages: list[MessageOut] = []
