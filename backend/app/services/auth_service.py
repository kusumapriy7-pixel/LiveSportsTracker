"""
auth_service.py
───────────────
Handles everything related to user identity:
  - Hashing passwords with bcrypt (one-way, cannot be reversed)
  - Verifying a plain password against a stored hash
  - Creating JWT access tokens (signed with our SECRET_KEY)
  - Decoding and validating tokens on protected routes

Why JWT?
  The browser sends the token with every request in the Authorization header.
  The server verifies the signature without touching the database — fast and
  stateless. Tokens expire after ACCESS_TOKEN_EXPIRE_MINUTES (default 30 min).

Why bcrypt?
  It is deliberately slow to compute, so brute-force attacks are impractical.
  passlib handles the salt and work-factor automatically.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.user import User

# passlib context — bcrypt is the hashing algorithm
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ── Password helpers ─────────────────────────────────────────────────────────

def hash_password(plain: str) -> str:
    """Return the bcrypt hash of a plain-text password."""
    return pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    """Return True if plain matches the stored hash."""
    return pwd_context.verify(plain, hashed)


# ── JWT helpers ──────────────────────────────────────────────────────────────

def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """
    Create a signed JWT containing `data`.
    The token expires after ACCESS_TOKEN_EXPIRE_MINUTES by default.

    The 'sub' (subject) claim should be the user's username.
    Example data: {"sub": "alice"}
    """
    payload = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    )
    payload["exp"] = expire
    return jwt.encode(payload, settings.secret_key, algorithm=settings.algorithm)


def decode_access_token(token: str) -> Optional[str]:
    """
    Decode a JWT and return the 'sub' (username) claim.
    Returns None if the token is invalid or expired.
    """
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=[settings.algorithm])
        return payload.get("sub")
    except JWTError:
        return None


# ── Database helpers ─────────────────────────────────────────────────────────

def get_user_by_username(db: Session, username: str) -> Optional[User]:
    return db.query(User).filter(User.username == username).first()


def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == email).first()


def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
    return db.query(User).filter(User.id == user_id).first()


def authenticate_user(db: Session, username: str, password: str) -> Optional[User]:
    """
    Return the User if username + password are correct, else None.
    Accepts either username or email as the first argument.
    """
    # Try username first, then email
    user = get_user_by_username(db, username) or get_user_by_email(db, username)
    if not user:
        return None
    if not verify_password(password, user.hashed_password):
        return None
    if not user.is_active:
        return None
    return user


def create_user(db: Session, username: str, email: str, password: str) -> User:
    """
    Create a new user with a hashed password.
    Raises ValueError if username or email already exists.
    """
    # Validate uniqueness
    if get_user_by_username(db, username):
        raise ValueError("Username already taken")
    if get_user_by_email(db, email):
        raise ValueError("Email already registered")

    user = User(
        username=username,
        email=email.lower().strip(),
        hashed_password=hash_password(password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user
