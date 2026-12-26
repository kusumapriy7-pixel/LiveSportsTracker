"""
match.py
────────
One cricket match. Status moves through:
  scheduled → live → completed

The score_data JSON column holds the full current scorecard from the API
so we can display it without re-fetching every time someone loads a page.
"""

from datetime import datetime
from sqlalchemy import String, DateTime, Boolean, ForeignKey, func, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import JSONB

from app.db.database import Base


class Match(Base):
    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    api_id: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)

    # Match identity
    name:        Mapped[str]       = mapped_column(String(300), nullable=False)
    match_type:  Mapped[str | None] = mapped_column(String(20))   # "t20" | "odi" | "test"
    venue:       Mapped[str | None] = mapped_column(String(300))

    # Timing
    date_time_gmt: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)

    # Teams — both sides of the match
    team1_id: Mapped[int | None] = mapped_column(ForeignKey("teams.id"))
    team2_id: Mapped[int | None] = mapped_column(ForeignKey("teams.id"))

    # Series this match belongs to (optional — some matches are standalone)
    series_id: Mapped[int | None] = mapped_column(ForeignKey("series.id"))

    # Match state
    status:     Mapped[str | None] = mapped_column(String(300))   # human-readable, e.g. "India won by 6 wkts"
    match_state: Mapped[str] = mapped_column(String(20), default="scheduled", index=True)
    # match_state values: "scheduled" | "live" | "completed"

    is_featured: Mapped[bool] = mapped_column(Boolean, default=False)  # pinned on home page

    # Full scorecard data cached from the API as JSON
    # Avoids one API call per visitor; refreshed every 60 s during live matches
    score_data: Mapped[dict | None] = mapped_column(JSONB)

    # When we last pulled fresh data from the API
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    team1:    Mapped["Team | None"]   = relationship(foreign_keys=[team1_id], back_populates="home_matches")
    team2:    Mapped["Team | None"]   = relationship(foreign_keys=[team2_id], back_populates="away_matches")
    series:   Mapped["Series | None"] = relationship(back_populates="matches")
    innings:  Mapped[list["Innings"]] = relationship(back_populates="match", cascade="all, delete-orphan")
    favourited_by: Mapped[list["FavouriteMatch"]] = relationship(back_populates="match", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Match id={self.id} name={self.name!r} state={self.match_state!r}>"
