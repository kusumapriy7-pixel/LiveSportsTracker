"""
player.py
─────────
Cricket player profiles. Stats (runs, wickets, etc.) are stored
as JSON in the stats column so we don't need a separate stats table
for every format (Test, ODI, T20, IPL).
"""

from datetime import datetime, date
from sqlalchemy import String, Date, DateTime, Integer, ForeignKey, func, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import JSONB

from app.db.database import Base


class Player(Base):
    __tablename__ = "players"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # Match to API records
    api_id: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)

    # Basic info
    name:         Mapped[str]      = mapped_column(String(200), nullable=False, index=True)
    country:      Mapped[str | None] = mapped_column(String(100))
    date_of_birth: Mapped[date | None] = mapped_column(Date)
    batting_style: Mapped[str | None] = mapped_column(String(100))  # e.g. "Right-hand bat"
    bowling_style: Mapped[str | None] = mapped_column(String(100))  # e.g. "Right-arm fast"
    playing_role:  Mapped[str | None] = mapped_column(String(100))  # "Batsman" | "Bowler" | "All-rounder"
    photo_url:     Mapped[str | None] = mapped_column(String(500))

    # Career stats stored as flexible JSON — example structure:
    # {
    #   "t20": {"matches": 50, "runs": 1200, "avg": 35.2, "wickets": 10},
    #   "odi": {"matches": 30, "runs": 900, "avg": 32.1, "wickets": 5},
    #   "ipl": {"matches": 80, "runs": 2000, "avg": 38.0, "wickets": 15}
    # }
    stats: Mapped[dict | None] = mapped_column(JSONB)

    # Which team they currently play for (nullable — free agents, retired)
    team_id: Mapped[int | None] = mapped_column(ForeignKey("teams.id"))

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    team: Mapped["Team | None"] = relationship(back_populates="players")

    def __repr__(self) -> str:
        return f"<Player id={self.id} name={self.name!r}>"
