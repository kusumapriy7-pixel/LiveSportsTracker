"""
routes/favourites.py
────────────────────
Favourites endpoints — all require a valid JWT token.

Teams:
  GET    /api/favourites/teams            — list my starred teams
  POST   /api/favourites/teams/{team_id}  — star a team
  DELETE /api/favourites/teams/{team_id}  — un-star a team

Matches:
  GET    /api/favourites/matches              — list my starred matches
  POST   /api/favourites/matches/{match_id}   — star a match
  DELETE /api/favourites/matches/{match_id}   — un-star a match

My Teams page:
  GET    /api/favourites/my-teams/matches — matches involving my starred teams
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import Annotated

from app.db.database import get_db
from app.core.dependencies import CurrentUser
from app.models.team import Team
from app.models.match import Match
from app.models.favourite import FavouriteTeam, FavouriteMatch
from app.schemas.favourite import (
    FavouriteTeamOut,
    FavouriteMatchOut,
    MyTeamsResponse,
    MyMatchesResponse,
)
from app.schemas.match import MatchBrief, MatchListResponse
from datetime import datetime, timezone

router = APIRouter()
DbDep = Annotated[Session, Depends(get_db)]


# ── Favourite teams ──────────────────────────────────────────────────────────

@router.get("/teams", response_model=MyTeamsResponse, summary="My starred teams")
def list_favourite_teams(current_user: CurrentUser, db: DbDep):
    """Returns all teams the current user has starred."""
    favs = (
        db.query(FavouriteTeam)
        .filter_by(user_id=current_user.id)
        .order_by(FavouriteTeam.created_at.desc())
        .all()
    )
    return MyTeamsResponse(count=len(favs), teams=[FavouriteTeamOut.model_validate(f) for f in favs])


@router.post(
    "/teams/{team_id}",
    response_model=FavouriteTeamOut,
    status_code=status.HTTP_201_CREATED,
    summary="Star a team",
)
def add_favourite_team(team_id: int, current_user: CurrentUser, db: DbDep):
    """
    Stars a team for the current user.
    Returns 404 if the team doesn't exist in our database.
    Returns 409 if already starred.
    """
    team = db.query(Team).filter_by(id=team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")

    existing = db.query(FavouriteTeam).filter_by(
        user_id=current_user.id, team_id=team_id
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="Team already in favourites")

    fav = FavouriteTeam(user_id=current_user.id, team_id=team_id)
    db.add(fav)
    db.commit()
    db.refresh(fav)
    return FavouriteTeamOut.model_validate(fav)


@router.delete(
    "/teams/{team_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Un-star a team",
)
def remove_favourite_team(team_id: int, current_user: CurrentUser, db: DbDep):
    """Removes a team from the current user's favourites."""
    fav = db.query(FavouriteTeam).filter_by(
        user_id=current_user.id, team_id=team_id
    ).first()
    if not fav:
        raise HTTPException(status_code=404, detail="Team not in favourites")
    db.delete(fav)
    db.commit()


# ── Favourite matches ─────────────────────────────────────────────────────────

@router.get("/matches", response_model=MyMatchesResponse, summary="My starred matches")
def list_favourite_matches(current_user: CurrentUser, db: DbDep):
    """Returns all matches the current user has starred."""
    favs = (
        db.query(FavouriteMatch)
        .filter_by(user_id=current_user.id)
        .order_by(FavouriteMatch.created_at.desc())
        .all()
    )
    return MyMatchesResponse(count=len(favs), matches=[FavouriteMatchOut.model_validate(f) for f in favs])


@router.post(
    "/matches/{match_id}",
    response_model=FavouriteMatchOut,
    status_code=status.HTTP_201_CREATED,
    summary="Star a match",
)
def add_favourite_match(match_id: int, current_user: CurrentUser, db: DbDep):
    """Stars a match for the current user."""
    match = db.query(Match).filter_by(id=match_id).first()
    if not match:
        raise HTTPException(status_code=404, detail="Match not found")

    existing = db.query(FavouriteMatch).filter_by(
        user_id=current_user.id, match_id=match_id
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="Match already in favourites")

    fav = FavouriteMatch(user_id=current_user.id, match_id=match_id)
    db.add(fav)
    db.commit()
    db.refresh(fav)
    return FavouriteMatchOut.model_validate(fav)


@router.delete(
    "/matches/{match_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Un-star a match",
)
def remove_favourite_match(match_id: int, current_user: CurrentUser, db: DbDep):
    """Removes a match from the current user's favourites."""
    fav = db.query(FavouriteMatch).filter_by(
        user_id=current_user.id, match_id=match_id
    ).first()
    if not fav:
        raise HTTPException(status_code=404, detail="Match not in favourites")
    db.delete(fav)
    db.commit()


# ── My Teams — upcoming matches ───────────────────────────────────────────────

@router.get(
    "/my-teams/matches",
    response_model=MatchListResponse,
    summary="Upcoming matches for my starred teams",
)
def my_teams_matches(current_user: CurrentUser, db: DbDep):
    """
    Returns scheduled and live matches that involve any of
    the current user's starred teams. Used on the 'My Teams' page.
    """
    # Get IDs of teams the user has starred
    fav_team_ids = [
        f.team_id for f in
        db.query(FavouriteTeam).filter_by(user_id=current_user.id).all()
    ]

    if not fav_team_ids:
        return MatchListResponse(
            count=0,
            last_updated=datetime.now(timezone.utc),
            matches=[],
        )

    # Find matches where either team is in the user's favourites
    matches = (
        db.query(Match)
        .filter(
            Match.match_state.in_(["live", "scheduled"]),
            (Match.team1_id.in_(fav_team_ids)) | (Match.team2_id.in_(fav_team_ids)),
        )
        .order_by(Match.date_time_gmt.asc().nullslast())
        .limit(50)
        .all()
    )

    from app.schemas.match import MatchBrief
    return MatchListResponse(
        count=len(matches),
        last_updated=datetime.now(timezone.utc),
        matches=[MatchBrief.model_validate(m) for m in matches],
    )
