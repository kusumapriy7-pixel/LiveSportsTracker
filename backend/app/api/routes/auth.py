"""
routes/auth.py
──────────────
Authentication endpoints:

  POST /api/auth/register        — create a new account
  POST /api/auth/login           — log in, receive a JWT
  POST /api/auth/login/form      — same but accepts HTML form data (for /docs)
  GET  /api/auth/me              — get current user profile (requires token)
  PUT  /api/auth/me/password     — change password (requires token)

Security rules enforced here:
  - Passwords are never logged or returned in responses
  - All input is validated by Pydantic before hitting the database
  - Rate limiting (future phase) will sit in front of /login
"""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from typing import Annotated

from app.db.database import get_db
from app.core.dependencies import CurrentUser
from app.services.auth_service import (
    authenticate_user,
    create_user,
    create_access_token,
    verify_password,
    hash_password,
)
from app.schemas.auth import (
    RegisterRequest,
    LoginRequest,
    ChangePasswordRequest,
    UserOut,
    TokenResponse,
)

router = APIRouter()
DbDep = Annotated[Session, Depends(get_db)]


# ── Register ─────────────────────────────────────────────────────────────────

@router.post(
    "/register",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new account",
)
def register(body: RegisterRequest, db: DbDep):
    """
    Creates a new user account.
    Returns the public user profile (no password hash).
    Returns 409 if username or email already exists.
    """
    try:
        user = create_user(db, body.username, body.email, body.password)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc))
    return UserOut.model_validate(user)


# ── Login (JSON) ──────────────────────────────────────────────────────────────

@router.post("/login", response_model=TokenResponse, summary="Log in with username/email")
def login(body: LoginRequest, db: DbDep):
    """
    Returns a JWT access token on success.
    The token must be sent as:  Authorization: Bearer <token>
    on all protected routes.
    """
    user = authenticate_user(db, body.username, body.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username/email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = create_access_token({"sub": user.username})
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


# ── Login (OAuth2 form — used by /docs Authorize button) ─────────────────────

@router.post("/login/form", response_model=TokenResponse, include_in_schema=False)
def login_form(
    form: Annotated[OAuth2PasswordRequestForm, Depends()],
    db:   DbDep,
):
    """OAuth2 password flow — used only by the /docs UI."""
    user = authenticate_user(db, form.username, form.password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = create_access_token({"sub": user.username})
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


# ── Current user profile ──────────────────────────────────────────────────────

@router.get("/me", response_model=UserOut, summary="Get my profile")
def get_me(current_user: CurrentUser):
    """Returns the profile of the currently logged-in user."""
    return UserOut.model_validate(current_user)


# ── Change password ───────────────────────────────────────────────────────────

@router.put("/me/password", response_model=dict, summary="Change my password")
def change_password(
    body:         ChangePasswordRequest,
    current_user: CurrentUser,
    db:           DbDep,
):
    """
    Changes the current user's password.
    Requires the existing password to be supplied for verification.
    """
    if not verify_password(body.current_password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    current_user.hashed_password = hash_password(body.new_password)
    db.commit()
    return {"message": "Password changed successfully"}
