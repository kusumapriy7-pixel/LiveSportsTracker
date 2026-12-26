"""
schemas/auth.py
───────────────
Pydantic shapes for authentication requests and responses.

Validation rules are defined here — FastAPI enforces them automatically
before the route function even runs.
"""

import re
from pydantic import BaseModel, EmailStr, field_validator


# ── Request bodies ────────────────────────────────────────────────────────────

class RegisterRequest(BaseModel):
    username: str
    email:    EmailStr
    password: str

    @field_validator("username")
    @classmethod
    def username_valid(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 3:
            raise ValueError("Username must be at least 3 characters")
        if len(v) > 50:
            raise ValueError("Username must be 50 characters or fewer")
        if not re.match(r"^[a-zA-Z0-9_]+$", v):
            raise ValueError("Username may only contain letters, numbers and underscores")
        return v

    @field_validator("password")
    @classmethod
    def password_strong(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        return v


class LoginRequest(BaseModel):
    """Used for the JSON login endpoint (not the OAuth2 form)."""
    username: str   # accepts username or email
    password: str


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password:     str

    @field_validator("new_password")
    @classmethod
    def password_strong(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("New password must be at least 8 characters")
        return v


# ── Response bodies ───────────────────────────────────────────────────────────

class UserOut(BaseModel):
    """Public user info — never includes the password hash."""
    id:         int
    username:   str
    email:      str
    is_active:  bool
    is_verified: bool

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    """Returned after a successful login."""
    access_token: str
    token_type:   str = "bearer"
    user:         UserOut
