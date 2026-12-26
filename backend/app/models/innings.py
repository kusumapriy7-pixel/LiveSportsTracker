"""
innings.py
──────────
One innings in a match (e.g. India 1st innings, Australia 2nd innings).
Stores runs, wickets, overs, and a full batting/bowling breakdown as JSON.
"""

from datetime import datetime
from sqlalchemy import String, Integer, Float, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import JSONB

from app.db.database import Base


class Innings(Base):
    __tablename__ = "innings"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    match_id: Mapped[int] = mapped_column(ForeignKey("matches.id"), nullable=False, index=True)

    # Which team batted in this innings
    batting_team_id: Mapped[int | None] = mapped_column(ForeignKey("teams.id"))

    innings_number: Mapped[int] = mapped_column(Integer, nullable=False)   # 1, 2, 3, or 4

    # Score summary
    runs:    Mapped[int | None]   = mapped_column(Integer)
    wickets: Mapped[int | None]   = mapped_column(Integer)
    overs:   Mapped[float | None] = mapped_column(Float)   # e.g. 18.4 means 18 overs 4 balls

    # Full batting and bowling details as JSON
    # batting:  list of {batsman, runs, balls, fours, sixes, strike_rate, dismissal}
    # bowling:  list of {bowler, overs, maidens, runs, wickets, economy}
    batting_details:  Mapped[list | None] = mapped_column(JSONB)
    bowling_details:  Mapped[list | None] = mapped_column(JSONB)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationships
    match:        Mapped["Match"]      = relationship(back_populates="innings")
    batting_team: Mapped["Team | None"] = relationship(foreign_keys=[batting_team_id])

    def __repr__(self) -> str:
        return f"<Innings match={self.match_id} innings={self.innings_number} {self.runs}/{self.wickets}>"
