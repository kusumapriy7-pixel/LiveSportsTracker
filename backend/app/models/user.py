"""
user.py
───────
The users table. Passwords are NEVER stored as plain text —
only the bcrypt hash is saved. The hashing happens in the auth service.
"""

from datetime import datetime
from sqlalchemy import String, Boolean, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class User(Base):
    __tablename__ = "users"

    # Primary key — auto-incrementing integer
    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # Login details
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True, nullable=False)
    email: Mapped[str]    = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)

    # Account state
    is_active: Mapped[bool]  = mapped_column(Boolean, default=True)
    is_verified: Mapped[bool] = mapped_column(Boolean, default=False)

    # Timestamps — set automatically by the database
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships — lets us do user.favourite_teams in Python
    favourite_teams:   Mapped[list["FavouriteTeam"]]  = relationship(back_populates="user", cascade="all, delete-orphan")
    favourite_matches: Mapped[list["FavouriteMatch"]] = relationship(back_populates="user", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<User id={self.id} username={self.username!r}>"
