"""
team.py
───────
Cricket teams — both IPL franchises and international sides.
Teams come from the API and are cached here so we can link
players, matches, and favourites to them without hitting the API
every time.
"""

from datetime import datetime
from sqlalchemy import String, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Team(Base):
    __tablename__ = "teams"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # The API's own ID for this team — lets us match API responses to DB rows
    api_id: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)

    name:        Mapped[str] = mapped_column(String(200), nullable=False)
    short_name:  Mapped[str | None] = mapped_column(String(20))   # e.g. "MI", "IND"
    country:     Mapped[str | None] = mapped_column(String(100))
    team_type:   Mapped[str | None] = mapped_column(String(50))   # "international" | "franchise"
    logo_url:    Mapped[str | None] = mapped_column(String(500))

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Relationships
    players:           Mapped[list["Player"]]        = relationship(back_populates="team")
    home_matches:      Mapped[list["Match"]]         = relationship(foreign_keys="Match.team1_id", back_populates="team1")
    away_matches:      Mapped[list["Match"]]         = relationship(foreign_keys="Match.team2_id", back_populates="team2")
    favourite_by:      Mapped[list["FavouriteTeam"]] = relationship(back_populates="team", cascade="all, delete-orphan")

    def __repr__(self) -> str:
        return f"<Team id={self.id} name={self.name!r}>"
