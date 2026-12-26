"""
schemas/series.py
─────────────────
Pydantic shapes for series/tournament responses.
"""

from datetime import date, datetime
from pydantic import BaseModel


class SeriesBrief(BaseModel):
    id:          int
    api_id:      str
    name:        str
    short_name:  str | None = None
    series_type: str | None = None
    start_date:  date | None = None
    end_date:    date | None = None

    model_config = {"from_attributes": True}


class SeriesListResponse(BaseModel):
    count:   int
    series:  list[SeriesBrief]
