"""
sync_service.py
───────────────
Fetches data from the cricket API (via the cache) and writes it
into our PostgreSQL tables.

Why sync to the DB at all?
  - Lets us search, filter, and join data without hitting the API.
  - Keeps team and series records so foreign keys in matches work.
  - Lets users favourite teams that exist in our DB.

Each sync function is idempotent — running it twice doesn't duplicate rows.
It uses "upsert" logic: insert if new, update if already there.
"""

import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.match  import Match
from app.models.team   import Team
from app.models.series import Series
from app.models.player import Player
from app.services.cricket_api  import cricket_client, CricketAPIError
from app.services.cache_service import get_or_fetch

log = logging.getLogger(__name__)


# ── Internal helpers ─────────────────────────────────────────────────────────

def _upsert_team(db: Session, raw: dict) -> Team | None:
    """
    Given a raw team dict from the API, create or update the Team row.
    Returns the Team object, or None if the input is missing an ID.
    """
    api_id = raw.get("id") or raw.get("teamid")
    if not api_id:
        return None

    team = db.query(Team).filter_by(api_id=str(api_id)).first()
    if not team:
        team = Team(api_id=str(api_id))
        db.add(team)

    team.name       = raw.get("name", team.name or "Unknown")
    team.short_name = raw.get("shortname") or raw.get("shortName")
    team.country    = raw.get("country")
    team.logo_url   = raw.get("img") or raw.get("logo")
    return team


def _upsert_series(db: Session, raw: dict) -> Series | None:
    """Create or update a Series row from an API dict."""
    api_id = raw.get("id")
    if not api_id:
        return None

    series = db.query(Series).filter_by(api_id=str(api_id)).first()
    if not series:
        series = Series(api_id=str(api_id))
        db.add(series)

    series.name        = raw.get("name", series.name or "Unknown Series")
    series.short_name  = raw.get("shortname")
    series.series_type = raw.get("seriestype") or raw.get("type")

    # Parse start/end dates if present (format: "YYYY-MM-DD")
    for attr, key in [("start_date", "startdt"), ("end_date", "enddt")]:
        raw_date = raw.get(key)
        if raw_date:
            try:
                from datetime import date
                setattr(series, attr, date.fromisoformat(raw_date[:10]))
            except (ValueError, TypeError):
                pass

    return series


def _parse_match_state(raw: dict) -> str:
    """
    Map the API's match status string to one of our three states.
    """
    ms = (raw.get("matchStarted"), raw.get("matchEnded"))
    if ms == (True, True):
        return "completed"
    if ms == (True, False):
        return "live"
    return "scheduled"


# ── Public sync functions ────────────────────────────────────────────────────

def sync_current_matches(db: Session) -> list[dict]:
    """
    Fetch live matches from the API (cached for 60 s) and upsert them.
    Returns the raw API list for the route to serialise.
    """
    raw_matches = get_or_fetch(
        db,
        cache_key="currentMatches",
        fetch_fn=cricket_client.get_current_matches,
        endpoint="currentMatches",
    )

    for raw in raw_matches:
        _upsert_match(db, raw)

    db.commit()
    return raw_matches


def sync_matches(db: Session, offset: int = 0) -> list[dict]:
    """
    Fetch the general match schedule (cached for 10 min) and upsert.
    """
    cache_key = f"matches_offset_{offset}"
    raw_matches = get_or_fetch(
        db,
        cache_key=cache_key,
        fetch_fn=lambda: cricket_client.get_matches(offset=offset),
        endpoint="matches",
    )

    for raw in raw_matches:
        _upsert_match(db, raw)

    db.commit()
    return raw_matches


def _upsert_match(db: Session, raw: dict) -> Match | None:
    """Create or update a Match row. Teams and series are upserted too."""
    api_id = raw.get("id")
    if not api_id:
        return None

    match = db.query(Match).filter_by(api_id=str(api_id)).first()
    if not match:
        match = Match(api_id=str(api_id))
        db.add(match)

    match.name        = raw.get("name", match.name or "Unknown Match")
    match.match_type  = raw.get("matchType")
    match.venue       = raw.get("venue")
    match.status      = raw.get("status")
    match.match_state = _parse_match_state(raw)

    # Parse the match date
    dt_str = raw.get("dateTimeGMT") or raw.get("date")
    if dt_str:
        try:
            match.date_time_gmt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        except (ValueError, TypeError):
            pass

    # Upsert both teams
    teams_raw = raw.get("teams", [])
    team_objs = []
    for t in teams_raw:
        # Sometimes "teams" is a list of name strings, sometimes dicts
        if isinstance(t, str):
            existing = db.query(Team).filter(Team.name == t).first()
            if existing:
                team_objs.append(existing)
        elif isinstance(t, dict):
            obj = _upsert_team(db, t)
            if obj:
                team_objs.append(obj)

    # Also check teamInfo array which has richer data
    for t in raw.get("teamInfo", []):
        obj = _upsert_team(db, t)
        if obj:
            # match up by name to assign team1/team2
            team_objs = [obj if (existing.name == obj.name) else existing
                         for existing in team_objs]

    db.flush()  # get IDs for teams before assigning to match

    if len(team_objs) >= 1:
        match.team1_id = team_objs[0].id
    if len(team_objs) >= 2:
        match.team2_id = team_objs[1].id

    # Upsert series
    series_raw = raw.get("series") or {}
    if isinstance(series_raw, dict) and series_raw.get("id"):
        series_obj = _upsert_series(db, series_raw)
        db.flush()
        if series_obj:
            match.series_id = series_obj.id

    # Cache the full score data
    if raw.get("score"):
        match.score_data   = raw
        match.last_synced_at = datetime.now(timezone.utc)

    return match


def sync_series(db: Session, offset: int = 0) -> list[dict]:
    """
    Fetch series/tournament list (cached 1 hr) and upsert.
    """
    cache_key = f"series_offset_{offset}"
    raw_series = get_or_fetch(
        db,
        cache_key=cache_key,
        fetch_fn=lambda: cricket_client.get_series(offset=offset),
        endpoint="series",
    )

    for raw in raw_series:
        _upsert_series(db, raw)

    db.commit()
    return raw_series


def sync_match_scorecard(db: Session, match_api_id: str) -> dict:
    """
    Fetch the full scorecard for one match and store it on the Match row.
    Returns the raw scorecard dict.
    """
    cache_key = f"match_info_{match_api_id}"
    scorecard = get_or_fetch(
        db,
        cache_key=cache_key,
        fetch_fn=lambda: cricket_client.get_match_info(match_api_id),
        endpoint="match_info",
    )

    match = db.query(Match).filter_by(api_id=match_api_id).first()
    if match:
        match.score_data     = scorecard
        match.last_synced_at = datetime.now(timezone.utc)
        match.match_state    = _parse_match_state(scorecard)
        db.commit()

    return scorecard


def search_players_api(db: Session, name: str) -> list[dict]:
    """
    Search players by name (cached 24 hrs per search term).
    Returns the raw API list.
    """
    cache_key = f"players_search_{name.lower().replace(' ', '_')}"
    return get_or_fetch(
        db,
        cache_key=cache_key,
        fetch_fn=lambda: cricket_client.search_players(name),
        endpoint="players",
    )


def get_player_info(db: Session, player_api_id: str) -> dict:
    """
    Fetch one player's profile and stats (cached 24 hrs).
    """
    cache_key = f"player_info_{player_api_id}"
    return get_or_fetch(
        db,
        cache_key=cache_key,
        fetch_fn=lambda: cricket_client.get_player_info(player_api_id),
        endpoint="players",
    )
