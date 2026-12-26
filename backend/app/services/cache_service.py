"""
cache_service.py
────────────────
Database-backed cache that sits in front of the cricket API.

Before every API call we check api_cache for a fresh entry.
  - Fresh  → return cached data (zero API hits used)
  - Stale  → call the API, store the result, return fresh data

TTL values (how long each type stays fresh):
  currentMatches : 60 seconds   — live scores, need frequent updates
  matches        : 600 seconds  — schedules change rarely
  series         : 3600 seconds — tournament list changes even less
  series_info    : 3600 seconds
  match_info     : 60 seconds   — scorecard updates during a live match
  players        : 86400 seconds — career stats, once a day is enough

This design means that even if 100 people load the home page at once,
we only make ONE API call every 60 seconds, not 100.
"""

import logging
from datetime import datetime, timezone
from typing import Any, Callable

from sqlalchemy.orm import Session

from app.models.cache import ApiCache

log = logging.getLogger(__name__)

# TTL in seconds for each endpoint type
TTL_MAP: dict[str, int] = {
    "currentMatches": 60,
    "matches":        600,
    "series":         3600,
    "series_info":    3600,
    "match_info":     60,
    "players":        86400,
    "playerStats":    86400,
}
DEFAULT_TTL = 300  # 5 minutes fallback


def _is_fresh(entry: ApiCache) -> bool:
    """Return True if the cache entry is still within its TTL."""
    now = datetime.now(timezone.utc)
    # fetched_at may be naive (no timezone) depending on the DB driver
    fetched = entry.fetched_at
    if fetched.tzinfo is None:
        fetched = fetched.replace(tzinfo=timezone.utc)
    age_seconds = (now - fetched).total_seconds()
    return age_seconds < entry.ttl_seconds


def get_or_fetch(
    db: Session,
    cache_key: str,
    fetch_fn: Callable[[], Any],
    endpoint: str = "",
) -> Any:
    """
    Return cached data if fresh, otherwise call fetch_fn() and cache the result.

    Args:
        db:        SQLAlchemy session
        cache_key: unique string identifying this cached item
                   (e.g. "currentMatches" or "match_info_abc123")
        fetch_fn:  zero-argument callable that calls the cricket API
        endpoint:  endpoint name used to look up TTL (defaults to cache_key)

    Returns:
        The API response data (from cache or fresh from the API)
    """
    endpoint = endpoint or cache_key
    ttl = TTL_MAP.get(endpoint, DEFAULT_TTL)

    # Check the cache first
    entry: ApiCache | None = db.query(ApiCache).filter_by(cache_key=cache_key).first()

    if entry and _is_fresh(entry):
        log.debug("Cache HIT  — key=%s age=%.0fs", cache_key, ttl)
        return entry.response_data

    # Cache miss or stale — call the real API
    log.info("Cache MISS — key=%s, fetching from API", cache_key)
    fresh_data = fetch_fn()

    if entry:
        # Update the existing row
        entry.response_data = fresh_data
        entry.fetched_at    = datetime.now(timezone.utc)
        entry.ttl_seconds   = ttl
    else:
        # Insert a new row
        entry = ApiCache(
            cache_key=cache_key,
            response_data=fresh_data,
            ttl_seconds=ttl,
            fetched_at=datetime.now(timezone.utc),
        )
        db.add(entry)

    db.commit()
    return fresh_data


def invalidate(db: Session, cache_key: str) -> None:
    """Force-expire one cache entry (useful after a manual data update)."""
    entry = db.query(ApiCache).filter_by(cache_key=cache_key).first()
    if entry:
        db.delete(entry)
        db.commit()
        log.info("Cache invalidated — key=%s", cache_key)
