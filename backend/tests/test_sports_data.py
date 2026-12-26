"""
test_sports_data.py
───────────────────
Phase 3 tests — verify the cricket API integration, caching and routes.

Tests are split into two groups:
  1. Unit tests  — mock the cricket API so we don't burn daily quota
  2. Route tests — use FastAPI's TestClient against our actual routes

Run with:  pytest tests/test_sports_data.py -v
"""

from datetime import datetime, timezone
from unittest.mock import patch, MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.main import app
from app.core.config import settings
from app.db.database import Base, get_db
from app.models.match  import Match
from app.models.series import Series
from app.models.cache  import ApiCache

# ── Test database setup ──────────────────────────────────────────────────────
# We use the real livesports DB but roll back after every test.

engine = create_engine(settings.database_url)

@pytest.fixture()
def db():
    """Fresh DB session, rolled back after each test."""
    connection  = engine.connect()
    transaction = connection.begin()
    session     = Session(bind=connection)
    yield session
    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture()
def client(db):
    """TestClient that uses the rolled-back DB session."""
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


# ── Mock API data ────────────────────────────────────────────────────────────

MOCK_MATCH = {
    "id": "test-match-001",
    "name": "India vs Australia, 1st T20I",
    "matchType": "t20",
    "status": "India won by 6 wkts",
    "venue": "Wankhede Stadium, Mumbai",
    "dateTimeGMT": "2024-01-15T14:00:00+00:00",
    "matchStarted": True,
    "matchEnded": True,
    "teams": ["India", "Australia"],
    "teamInfo": [
        {"id": "ind-001", "name": "India",     "shortname": "IND", "img": ""},
        {"id": "aus-001", "name": "Australia", "shortname": "AUS", "img": ""},
    ],
    "score": [{"r": 185, "w": 4, "o": 20, "inning": "India Inning 1"}],
}

MOCK_SERIES = {
    "id": "series-ipl-2024",
    "name": "Indian Premier League 2024",
    "shortname": "IPL 2024",
    "seriestype": "league",
    "startdt": "2024-03-22",
    "enddt": "2024-05-26",
}

MOCK_PLAYER = {
    "id": "player-rohit-001",
    "name": "Rohit Sharma",
    "country": "India",
    "playerRole": "Batsman",
    "battingStyle": "Right-hand bat",
    "bowlingStyle": "Right-arm offbreak",
    "playerImg": "https://example.com/rohit.jpg",
}


# ── Cache service tests ──────────────────────────────────────────────────────

class TestCacheService:

    def test_cache_miss_calls_api(self, db):
        """When the cache is empty, fetch_fn must be called."""
        from app.services.cache_service import get_or_fetch
        called = []
        def fake_fetch():
            called.append(True)
            return [MOCK_MATCH]

        result = get_or_fetch(db, "test_key_miss", fake_fetch, "currentMatches")
        assert called, "fetch_fn was not called on cache miss"
        assert result == [MOCK_MATCH]

    def test_cache_hit_skips_api(self, db):
        """When a fresh cache entry exists, fetch_fn must NOT be called."""
        from app.services.cache_service import get_or_fetch

        # Pre-populate the cache
        db.add(ApiCache(
            cache_key="test_key_hit",
            response_data={"cached": True},
            ttl_seconds=3600,
            fetched_at=datetime.now(timezone.utc),
        ))
        db.flush()

        called = []
        result = get_or_fetch(db, "test_key_hit", lambda: called.append(True), "matches")
        assert not called, "fetch_fn was called despite a fresh cache entry"
        assert result == {"cached": True}


# ── Sync service tests ───────────────────────────────────────────────────────

class TestSyncService:

    @patch("app.services.sync_service.cricket_client")
    def test_sync_current_matches_creates_rows(self, mock_client, db):
        """sync_current_matches should upsert a Match row."""
        from app.services.sync_service import sync_current_matches
        mock_client.get_current_matches.return_value = [MOCK_MATCH]

        sync_current_matches(db)

        match = db.query(Match).filter_by(api_id="test-match-001").first()
        assert match is not None
        assert match.name == "India vs Australia, 1st T20I"
        assert match.match_state == "completed"

    @patch("app.services.sync_service.cricket_client")
    def test_sync_is_idempotent(self, mock_client, db):
        """Running sync twice should not create duplicate rows."""
        from app.services.sync_service import sync_current_matches
        mock_client.get_current_matches.return_value = [MOCK_MATCH]

        sync_current_matches(db)
        sync_current_matches(db)

        count = db.query(Match).filter_by(api_id="test-match-001").count()
        assert count == 1, f"Expected 1 row, got {count}"

    @patch("app.services.sync_service.cricket_client")
    def test_sync_series(self, mock_client, db):
        """sync_series should upsert a Series row."""
        from app.services.sync_service import sync_series
        mock_client.get_series.return_value = [MOCK_SERIES]

        sync_series(db)

        s = db.query(Series).filter_by(api_id="series-ipl-2024").first()
        assert s is not None
        assert "Premier League" in s.name


# ── Route tests ──────────────────────────────────────────────────────────────

class TestMatchRoutes:

    @patch("app.services.sync_service.cricket_client")
    def test_live_matches_returns_200(self, mock_client, client, db):
        """GET /api/matches/live must return 200."""
        mock_client.get_current_matches.return_value = []
        resp = client.get("/api/matches/live")
        assert resp.status_code == 200
        data = resp.json()
        assert "matches" in data
        assert "last_updated" in data

    @patch("app.services.sync_service.cricket_client")
    def test_matches_schedule_returns_200(self, mock_client, client, db):
        """GET /api/matches must return 200 with count and matches."""
        mock_client.get_matches.return_value = []
        resp = client.get("/api/matches")
        assert resp.status_code == 200
        assert "count" in resp.json()

    @patch("app.services.sync_service.cricket_client")
    def test_match_search(self, mock_client, client, db):
        """GET /api/matches/search?q=India must return 200."""
        mock_client.get_current_matches.return_value = []
        resp = client.get("/api/matches/search?q=India")
        assert resp.status_code == 200

    def test_match_detail_404(self, client, db):
        """GET /api/matches/nonexistent must return 404."""
        resp = client.get("/api/matches/nonexistent-id-xyz")
        assert resp.status_code == 404

    @patch("app.services.sync_service.cricket_client")
    def test_match_detail_found(self, mock_client, client, db):
        """GET /api/matches/{id} returns the match when it exists."""
        from app.services.sync_service import sync_current_matches
        mock_client.get_current_matches.return_value = [MOCK_MATCH]
        mock_client.get_match_info.return_value = MOCK_MATCH
        sync_current_matches(db)

        resp = client.get(f"/api/matches/{MOCK_MATCH['id']}")
        assert resp.status_code == 200
        assert resp.json()["api_id"] == MOCK_MATCH["id"]


class TestSeriesRoutes:

    @patch("app.services.sync_service.cricket_client")
    def test_series_list_returns_200(self, mock_client, client, db):
        """GET /api/series must return 200."""
        mock_client.get_series.return_value = []
        resp = client.get("/api/series")
        assert resp.status_code == 200

    def test_series_detail_404(self, client, db):
        """GET /api/series/nonexistent must return 404."""
        resp = client.get("/api/series/no-such-series")
        assert resp.status_code == 404


class TestPlayerRoutes:

    @patch("app.services.sync_service.cricket_client")
    def test_player_search_returns_200(self, mock_client, client, db):
        """GET /api/players/search?q=Rohit must return 200."""
        mock_client.search_players.return_value = [MOCK_PLAYER]
        resp = client.get("/api/players/search?q=Rohit")
        assert resp.status_code == 200
        data = resp.json()
        assert data["count"] == 1
        assert data["players"][0]["name"] == "Rohit Sharma"

    def test_player_search_requires_min_2_chars(self, client, db):
        """Search query shorter than 2 chars must return 422."""
        resp = client.get("/api/players/search?q=R")
        assert resp.status_code == 422

    @patch("app.services.sync_service.cricket_client")
    def test_player_detail_returns_200(self, mock_client, client, db):
        """GET /api/players/{id} must return a player detail."""
        mock_client.get_player_info.return_value = MOCK_PLAYER
        resp = client.get(f"/api/players/{MOCK_PLAYER['id']}")
        assert resp.status_code == 200
        assert resp.json()["name"] == "Rohit Sharma"
