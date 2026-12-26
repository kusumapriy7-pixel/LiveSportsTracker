"""
favourite.py
────────────
Two small tables that track what each user has starred:
  - FavouriteTeam:  user starred a team (gets match-day alerts for it)
  - FavouriteMatch: user starred a specific match
"""

from datetime import datetime
from sqlalchemy import DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class FavouriteTeam(Base):
    __tablename__ = "favourite_teams"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    team_id: Mapped[int] = mapped_column(ForeignKey("teams.id"), nullable=False, index=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # A user can only favourite each team once
    __table_args__ = (
        UniqueConstraint("user_id", "team_id", name="uq_favourite_team"),
    )

    # Relationships
    user: Mapped["User"] = relationship(back_populates="favourite_teams")
    team: Mapped["Team"] = relationship(back_populates="favourite_by")

    def __repr__(self) -> str:
        return f"<FavouriteTeam user={self.user_id} team={self.team_id}>"


class FavouriteMatch(Base):
    __tablename__ = "favourite_matches"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    user_id:  Mapped[int] = mapped_column(ForeignKey("users.id"),   nullable=False, index=True)
    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id"), nullable=False, index=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    __table_args__ = (
        UniqueConstraint("user_id", "match_id", name="uq_favourite_match"),
    )

    # Relationships
    user:  Mapped["User"]  = relationship(back_populates="favourite_matches")
    match: Mapped["Match"] = relationship(back_populates="favourited_by")

    def __repr__(self) -> str:
        return f"<FavouriteMatch user={self.user_id} match={self.match_id}>"
