from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=200)
    state: str | None = None
    preferred_language: str = "en"
    ai_consent_given: bool = False


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=16, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)


class VerifyEmailRequest(BaseModel):
    token: str = Field(min_length=16, max_length=256)


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=200)
    phone: str | None = Field(default=None, max_length=32)
    state: str | None = Field(default=None, max_length=80)
    city: str | None = Field(default=None, max_length=80)
    address: str | None = None
    preferred_language: str | None = Field(default=None, pattern="^(en|hi)$")
    theme: str | None = Field(default=None, pattern="^(light|dark|system)$")
    gstin: str | None = Field(default=None, max_length=20)
    organization_name: str | None = Field(default=None, max_length=200)
    data_retention_days: int | None = Field(default=None, ge=7, le=3650)
    ai_consent_given: bool | None = None


class UserProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    phone: str | None = None
    state: str | None = None
    city: str | None = None
    address: str | None = None
    preferred_language: str = "en"
    theme: str = "system"
    gstin: str | None = None
    organization_name: str | None = None
    data_retention_days: int = 365


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: str
    full_name: str
    role: str
    is_active: bool
    email_verified: bool
    ai_consent_given: bool
    ai_consent_at: datetime | None = None
    last_login_at: datetime | None = None
    created_at: datetime
    profile: UserProfileOut | None = None


class AuthResponse(BaseModel):
    user: UserOut
    csrf_token: str
    access_token_expires_in: int
    verification_token_preview: str | None = None  # Only returned in development/test when SMTP is unconfigured


class GenericMessage(BaseModel):
    message: str
    detail: str | None = None
    reset_token_preview: str | None = None  # Only returned in development/test when SMTP is unconfigured
