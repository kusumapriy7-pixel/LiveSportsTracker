"""
cache.py
────────
Stores recent API responses in the database so we don't burn
through the 100 hits/day limit.

How it works:
  Before calling the API, we check this table.
  If a fresh-enough row exists, we return that instead.
  If it's stale (or missing), we call the API and upsert a new row.

TTL (time-to-live) by endpoint type:
  - currentMatches : 60 seconds  (live scores)
  - matches        : 10 minutes  (schedules)
  - series         : 1 hour      (tournament list)
  - playerStats    : 24 hours    (career stats don't change mid-match)
"""

from datetime import datetime
from sqlalchemy import String, DateTime, Integer, func
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.dialects.postgresql import JSONB

from app.db.database import Base


class ApiCache(Base):
    __tablename__ = "api_cache"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)

    # The unique key for this cached response — e.g. "currentMatches" or "player_abc123"
    cache_key: Mapped[str] = mapped_column(String(300), unique=True, index=True, nullable=False)

    # The full API response body stored as JSON
    response_data: Mapped[dict] = mapped_column(JSONB, nullable=False)

    # How many seconds this entry stays fresh
    ttl_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=60)

    # When this entry was last fetched from the API
    fetched_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    def __repr__(self) -> str:
        return f"<ApiCache key={self.cache_key!r} fetched={self.fetched_at}>"
