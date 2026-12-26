"""
routes/series.py
────────────────
Series/tournament endpoints:

  GET /api/series          — list all series
  GET /api/series/{api_id} — one series with its match list
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Annotated

from app.db.database import get_db
from app.models.series import Series
from app.services import sync_service
from app.services.cricket_api import CricketAPIError
from app.schemas.series import SeriesBrief, SeriesListResponse

router = APIRouter()

DbDep = Annotated[Session, Depends(get_db)]


@router.get("", response_model=SeriesListResponse, summary="All series/tournaments")
def get_series(
    db:     DbDep,
    offset: int = Query(0, ge=0),
    limit:  int = Query(25, ge=1, le=100),
):
    """Returns a paginated list of cricket series and tournaments."""
    try:
        sync_service.sync_series(db, offset=offset)
    except CricketAPIError as exc:
        raise HTTPException(status_code=503, detail=f"Cricket API unavailable: {exc}")

    series = (
        db.query(Series)
        .order_by(Series.start_date.desc().nullslast())
        .limit(limit)
        .all()
    )

    return SeriesListResponse(count=len(series), series=[SeriesBrief.model_validate(s) for s in series])


@router.get("/{api_id}", response_model=SeriesBrief, summary="One series")
def get_series_detail(api_id: str, db: DbDep):
    """Returns one series. 404 if not found in our database yet."""
    series = db.query(Series).filter_by(api_id=api_id).first()
    if not series:
        raise HTTPException(status_code=404, detail="Series not found")
    return SeriesBrief.model_validate(series)
