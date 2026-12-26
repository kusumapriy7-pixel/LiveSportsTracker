"""
dependencies.py
───────────────
Reusable FastAPI dependencies.

The most important one is get_current_user — any route that needs
a logged-in user just adds:

    current_user: User = Depends(get_current_user)

FastAPI will automatically:
  1. Read the Authorization: Bearer <token> header
  2. Decode the JWT
  3. Load the user from the database
  4. Return 401 if anything fails

This keeps authentication logic out of individual route functions.
"""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.user import User
from app.services.auth_service import decode_access_token, get_user_by_username

# Tells FastAPI where clients get a token (used in /docs UI)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db:    Annotated[Session, Depends(get_db)],
) -> User:
    """
    Decode the JWT, look up the user, and return them.
    Raises HTTP 401 if the token is missing, invalid, or expired.
    """
    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired token. Please log in again.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    username = decode_access_token(token)
    if not username:
        raise credentials_error

    user = get_user_by_username(db, username)
    if not user or not user.is_active:
        raise credentials_error

    return user


# Type alias — shorthand for route signatures
CurrentUser = Annotated[User, Depends(get_current_user)]
