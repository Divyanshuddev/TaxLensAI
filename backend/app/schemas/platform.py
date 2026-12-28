from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class SubscriptionPlanOut(BaseModel):
    plan_code: str
    name: str
    monthly_price_inr: Decimal
    monthly_bill_limit: int
    features: list[str]


class SubscriptionStatusOut(BaseModel):
    plan_code: str
    status: str
    monthly_price_inr: Decimal
    monthly_bill_limit: int
    bills_used_this_month: int
    remaining_bills: int
    current_period_start: datetime | None = None
    current_period_end: datetime | None = None
    cancel_at_period_end: bool = False
    razorpay_configured: bool
    razorpay_mode: str


class CreateCheckoutRequest(BaseModel):
    plan_code: str = Field(pattern="^(personal|professional|business)$")


class VerifyPaymentRequest(BaseModel):
    razorpay_order_id: str
    razorpay_payment_id: str
    razorpay_signature: str
    plan_code: str = Field(pattern="^(personal|professional|business)$")


class FeedbackRequest(BaseModel):
    name: str | None = Field(default=None, max_length=160)
    email: str | None = Field(default=None, max_length=255)
    category: str = Field(default="general", pattern="^(general|bug|rule_correction|contact|feature)$")
    subject: str = Field(min_length=3, max_length=255)
    message: str = Field(min_length=10, max_length=4000)


class NotificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    message: str
    kind: str
    link_url: str | None = None
    is_read: bool
    created_at: datetime


class ProviderConfigUpdate(BaseModel):
    is_enabled: bool | None = None
    model_name: str | None = None
    base_url: str | None = None
    api_key: str | None = None
    timeout_seconds: int | None = Field(default=None, ge=5, le=180)
    max_tokens: int | None = Field(default=None, ge=256, le=32768)
    retry_limit: int | None = Field(default=None, ge=0, le=5)
    daily_cost_limit_usd: Decimal | None = Field(default=None, ge=0)
    priority: int | None = Field(default=None, ge=1, le=1000)


class WorkspaceCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    gstin: str | None = None
    state: str | None = None


class ApiKeyCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    workspace_id: str


class AdminUserUpdateRequest(BaseModel):
    role: str | None = Field(default=None, pattern="^(consumer|business_user|tax_reviewer|admin)$")
    is_active: bool | None = None


class FeedbackStatusUpdate(BaseModel):
    status: str = Field(pattern="^(open|in_review|resolved|closed)$")


class HealthOut(BaseModel):
    status: str
    app: str
    environment: str
    version: str = "1.0.0"
    timestamp: str
    checks: dict[str, Any] = Field(default_factory=dict)
