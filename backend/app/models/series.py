"""
series.py
─────────
A series or tournament — groups matches together.
Examples: IPL 2024, ICC T20 World Cup 2024, India tour of England 2024.
"""

from datetime import datetime, date
from sqlalchemy import String, Date, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Series(Base):
    __tablename__ = "series"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    api_id: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)

    name:       Mapped[str]       = mapped_column(String(300), nullable=False, index=True)
    short_name: Mapped[str | None] = mapped_column(String(100))
    series_type: Mapped[str | None] = mapped_column(String(50))  # "league" | "bilateral" | "tournament"

    start_date: Mapped[date | None] = mapped_column(Date)
    end_date:   Mapped[date | None] = mapped_column(Date)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # All matches that belong to this series
    matches: Mapped[list["Match"]] = relationship(back_populates="series")

    def __repr__(self) -> str:
        return f"<Series id={self.id} name={self.name!r}>"
