"""
routes/players.py
─────────────────
Player endpoints:

  GET /api/players/search?q=Rohit  — search by name
  GET /api/players/{api_id}        — full profile + career stats
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Annotated

from app.db.database import get_db
from app.services import sync_service
from app.services.cricket_api import CricketAPIError
from app.schemas.player import PlayerBrief, PlayerDetail, PlayerSearchResponse

router = APIRouter()

DbDep = Annotated[Session, Depends(get_db)]


@router.get("/search", response_model=PlayerSearchResponse, summary="Search players by name")
def search_players(
    db: DbDep,
    q:  str = Query(..., min_length=2, description="Player name to search"),
):
    """
    Searches the cricket API for players matching the name.
    Results are cached for 24 hours — career data rarely changes.
    """
    try:
        raw = sync_service.search_players_api(db, q)
    except CricketAPIError as exc:
        raise HTTPException(status_code=503, detail=f"Cricket API unavailable: {exc}")

    players = [
        PlayerBrief(
            api_id=p.get("id", ""),
            name=p.get("name", "Unknown"),
            country=p.get("country"),
            playing_role=p.get("playerRole") or p.get("role"),
            photo_url=p.get("playerImg") or p.get("img"),
        )
        for p in raw
        if p.get("id")
    ]

    return PlayerSearchResponse(count=len(players), players=players)


@router.get("/{api_id}", response_model=PlayerDetail, summary="Player profile and stats")
def get_player(api_id: str, db: DbDep):
    """
    Returns the full player profile including career batting/bowling stats.
    Data is cached for 24 hours.
    """
    try:
        raw = sync_service.get_player_info(db, api_id)
    except CricketAPIError as exc:
        raise HTTPException(status_code=503, detail=f"Cricket API unavailable: {exc}")

    if not raw:
        raise HTTPException(status_code=404, detail="Player not found")

    # The API returns a list when searching by id, or a single dict
    if isinstance(raw, list):
        raw = raw[0] if raw else {}

    return PlayerDetail(
        api_id=raw.get("id", api_id),
        name=raw.get("name", "Unknown"),
        country=raw.get("country"),
        date_of_birth=raw.get("dateOfBirth") or raw.get("dob"),
        batting_style=raw.get("battingStyle"),
        bowling_style=raw.get("bowlingStyle"),
        playing_role=raw.get("playerRole") or raw.get("role"),
        photo_url=raw.get("playerImg") or raw.get("img"),
        stats=raw.get("stats"),
    )
