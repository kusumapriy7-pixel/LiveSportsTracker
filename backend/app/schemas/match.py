"""
schemas/match.py
────────────────
Pydantic models that define the JSON shape of match responses.

"Schema" = what goes in and out of the API.
"Model"  = the database table (in app/models/).
They are intentionally separate so a DB change doesn't break the API contract.
"""

from datetime import datetime
from typing import Any
from pydantic import BaseModel


class TeamBrief(BaseModel):
    """Minimal team info embedded in a match response."""
    id:         int | None = None
    api_id:     str | None = None
    name:       str
    short_name: str | None = None
    logo_url:   str | None = None

    model_config = {"from_attributes": True}


class MatchBrief(BaseModel):
    """
    Compact match card — used on the home page and schedule list.
    Does NOT include the full scorecard to keep responses small.
    """
    id:            int
    api_id:        str
    name:          str
    match_type:    str | None = None
    venue:         str | None = None
    date_time_gmt: datetime | None = None
    status:        str | None = None
    match_state:   str         # "scheduled" | "live" | "completed"
    team1:         TeamBrief | None = None
    team2:         TeamBrief | None = None
    last_synced_at: datetime | None = None

    model_config = {"from_attributes": True}


class MatchDetail(MatchBrief):
    """
    Full match response — includes the raw scorecard JSON from the API.
    Used on the Match Detail page.
    """
    score_data: dict[str, Any] | None = None

    model_config = {"from_attributes": True}


class MatchListResponse(BaseModel):
    """Wrapper returned by list endpoints."""
    count:       int
    last_updated: datetime
    matches:     list[MatchBrief]
