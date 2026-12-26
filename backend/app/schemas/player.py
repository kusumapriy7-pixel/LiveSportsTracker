"""
schemas/player.py
─────────────────
Pydantic shapes for player responses.
"""

from datetime import date
from typing import Any
from pydantic import BaseModel


class PlayerBrief(BaseModel):
    """Compact player card for search results."""
    api_id:       str
    name:         str
    country:      str | None = None
    playing_role: str | None = None
    photo_url:    str | None = None

    model_config = {"from_attributes": True}


class PlayerDetail(PlayerBrief):
    """Full player profile including career stats."""
    date_of_birth: date | None = None
    batting_style: str | None = None
    bowling_style: str | None = None
    stats:         dict[str, Any] | None = None

    model_config = {"from_attributes": True}


class PlayerSearchResponse(BaseModel):
    count:   int
    players: list[PlayerBrief]
