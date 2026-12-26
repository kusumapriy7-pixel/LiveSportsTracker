"""
routes/matches.py
─────────────────
Match endpoints:

  GET /api/matches/live          — matches happening right now
  GET /api/matches               — full schedule (paginated)
  GET /api/matches/{api_id}      — full scorecard for one match
  GET /api/matches/search        — find matches by team name or status

All responses include a "last_updated" timestamp so the UI can show
"Updated 23 seconds ago" instead of implying data is real-time.
"""

from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.match import Match
from app.services import sync_service
from app.services.cricket_api import CricketAPIError
from app.schemas.match import MatchBrief, MatchDetail, MatchListResponse

router = APIRouter()

DbDep = Annotated[Session, Depends(get_db)]


# ── Live matches ─────────────────────────────────────────────────────────────

@router.get("/live", response_model=MatchListResponse, summary="Live matches right now")
def get_live_matches(db: DbDep):
    """
    Returns all matches currently in progress.
    Data is cached for 60 seconds — the UI should poll this endpoint.
    """
    try:
        sync_service.sync_current_matches(db)
    except CricketAPIError as exc:
        raise HTTPException(status_code=503, detail=f"Cricket API unavailable: {exc}")

    matches = (
        db.query(Match)
        .filter(Match.match_state == "live")
        .order_by(Match.date_time_gmt.desc().nullslast())
        .all()
    )

    return MatchListResponse(
        count=len(matches),
        last_updated=datetime.now(timezone.utc),
        matches=[MatchBrief.model_validate(m) for m in matches],
    )


# ── Match schedule ───────────────────────────────────────────────────────────

@router.get("", response_model=MatchListResponse, summary="All matches (schedule)")
def get_matches(
    db: DbDep,
    state: str | None = Query(None, description="Filter: scheduled | live | completed"),
    offset: int       = Query(0, ge=0, description="Pagination offset for API fetch"),
    limit:  int       = Query(25, ge=1, le=100, description="Max rows to return"),
):
    """
    Returns the full match schedule.
    Use ?state=scheduled for upcoming, ?state=completed for results.
    """
    try:
        sync_service.sync_matches(db, offset=offset)
    except CricketAPIError as exc:
        raise HTTPException(status_code=503, detail=f"Cricket API unavailable: {exc}")

    query = db.query(Match)
    if state:
        query = query.filter(Match.match_state == state)

    matches = (
        query
        .order_by(Match.date_time_gmt.desc().nullslast())
        .limit(limit)
        .all()
    )

    return MatchListResponse(
        count=len(matches),
        last_updated=datetime.now(timezone.utc),
        matches=[MatchBrief.model_validate(m) for m in matches],
    )


# ── Match search ─────────────────────────────────────────────────────────────

@router.get("/search", response_model=MatchListResponse, summary="Search matches by team name")
def search_matches(
    db: DbDep,
    q:     str = Query(..., min_length=2, description="Team name or match name fragment"),
    limit: int = Query(20, ge=1, le=50),
):
    """
    Case-insensitive search across match names.
    Example: /api/matches/search?q=India
    """
    matches = (
        db.query(Match)
        .filter(Match.name.ilike(f"%{q}%"))
        .order_by(Match.date_time_gmt.desc().nullslast())
        .limit(limit)
        .all()
    )

    return MatchListResponse(
        count=len(matches),
        last_updated=datetime.now(timezone.utc),
        matches=[MatchBrief.model_validate(m) for m in matches],
    )


# ── Single match detail ───────────────────────────────────────────────────────

@router.get("/{api_id}", response_model=MatchDetail, summary="Full scorecard for one match")
def get_match_detail(api_id: str, db: DbDep):
    """
    Returns the complete scorecard including innings, batting and bowling details.
    Scorecard data is cached for 60 seconds during live matches.
    """
    # First make sure the match row exists in our DB
    match = db.query(Match).filter_by(api_id=api_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")

    # Fetch/refresh the scorecard
    try:
        sync_service.sync_match_scorecard(db, api_id)
        db.refresh(match)
    except CricketAPIError as exc:
        # Return what we have even if the API is down
        pass

    return MatchDetail.model_validate(match)
