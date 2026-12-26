"""
schemas/favourite.py
────────────────────
Pydantic shapes for favourites responses.
"""

from datetime import datetime
from pydantic import BaseModel
from app.schemas.match import MatchBrief
from app.schemas.match import TeamBrief


class FavouriteTeamOut(BaseModel):
    id:         int
    team_id:    int
    created_at: datetime
    team:       TeamBrief | None = None

    model_config = {"from_attributes": True}


class FavouriteMatchOut(BaseModel):
    id:         int
    match_id:   int
    created_at: datetime
    match:      MatchBrief | None = None

    model_config = {"from_attributes": True}


class MyTeamsResponse(BaseModel):
    count:   int
    teams:   list[FavouriteTeamOut]


class MyMatchesResponse(BaseModel):
    count:   int
    matches: list[FavouriteMatchOut]
