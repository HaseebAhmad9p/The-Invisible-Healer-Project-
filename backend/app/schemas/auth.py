from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=8, max_length=128)
    name: str = Field(..., min_length=1, max_length=120)


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(..., min_length=3, max_length=254)
    password: str = Field(..., min_length=8, max_length=128)


class GoogleVerifyRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id_token: str = Field(..., min_length=20)


class VerifyEmailRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(..., min_length=20, max_length=512)


class ForgotPasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str = Field(..., min_length=3, max_length=254)


class ResetPasswordRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str = Field(..., min_length=20, max_length=512)
    new_password: str = Field(..., min_length=8, max_length=128)


class AuthUserResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    is_guest: bool = False
    email: str | None = None
    email_verified: bool = False
    name: str | None = None
    avatar_url: str | None = None
    created_at: datetime | None = None
    last_login_at: datetime | None = None


class AuthResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    user: AuthUserResponse


class ActionResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str
    debug_url: str | None = None


class AuthSessionItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    created_at: datetime | None = None
    expires_at: datetime | None = None
    ip: str | None = None
    user_agent: str | None = None
    is_current: bool = False


class AuthSessionsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sessions: list[AuthSessionItem]


class AuthSecurityAlertItem(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    event: str
    created_at: datetime | None = None
    metadata: dict


class AuthSecurityAlertsResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    alerts: list[AuthSecurityAlertItem]
