import uuid
from datetime import datetime
from typing import Literal

from pydantic import EmailStr, Field, field_validator

from app.schemas.common import StrictSchema


def _validate_phone(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if len(cleaned) < 8 or len(cleaned) > 20:
        raise ValueError("Phone number must be between 8 and 20 characters")
    if not all(c.isdigit() or c in "+- " for c in cleaned):
        raise ValueError("Phone number contains invalid characters")
    return cleaned


class RegisterRequest(StrictSchema):
    email: EmailStr
    phone: str | None = Field(default=None, max_length=20)
    full_name: str = Field(min_length=2, max_length=140)
    password: str = Field(min_length=10, max_length=128)
    account_type: Literal["STUDENT", "PARENT_GUARDIAN", "INSTITUTE_OWNER"] = "STUDENT"
    institute_name: str | None = Field(default=None, min_length=2, max_length=160)
    institute_slug: str | None = Field(default=None, min_length=2, max_length=80)
    institute_city: str | None = Field(default=None, max_length=80)
    institute_id: uuid.UUID | None = None

    @field_validator("phone")
    @classmethod
    def check_phone(cls, v: str | None) -> str | None:
        return _validate_phone(v)


class VerifyAccountRequest(StrictSchema):
    email: EmailStr
    verification_code: str = Field(min_length=6, max_length=16)


class LoginRequest(StrictSchema):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    institute_id: uuid.UUID | None = None
    device_registration_id: str | None = Field(default=None, max_length=128)
    client_type: Literal["WEB", "ANDROID"] = "WEB"


class MfaVerifyRequest(StrictSchema):
    challenge_token: str = Field(min_length=16, max_length=256)
    totp_code: str = Field(min_length=6, max_length=8)


class MfaSetupConfirmRequest(StrictSchema):
    totp_code: str = Field(min_length=6, max_length=8)


class PasswordResetRequest(StrictSchema):
    email: EmailStr


class PasswordResetConfirmRequest(StrictSchema):
    email: EmailStr
    reset_token: str = Field(min_length=16, max_length=256)
    new_password: str = Field(min_length=10, max_length=128)


class IpRecoveryVerifyRequest(StrictSchema):
    totp_code: str = Field(min_length=6, max_length=8)


class LoginResponse(StrictSchema):
    status: Literal["AUTHENTICATED", "MFA_REQUIRED", "MFA_SETUP_REQUIRED"]
    access_token: str | None = None
    csrf_token: str | None = None
    challenge_token: str | None = None
    user_id: uuid.UUID
    institute_id: uuid.UUID | None = None
    role: str | None = None
    mfa_verified: bool = False


class UserMeResponse(StrictSchema):
    id: uuid.UUID
    email: str
    phone: str | None
    full_name: str
    is_verified: bool
    mfa_enabled: bool
    institute_id: uuid.UUID | None
    role: str | None
    permissions: list[str]
    created_at: datetime


class UpdateProfileRequest(StrictSchema):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=20)


class ChangePasswordRequest(StrictSchema):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=10, max_length=128)
