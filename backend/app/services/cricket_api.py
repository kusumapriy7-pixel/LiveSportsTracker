"""
cricket_api.py
──────────────
Low-level client for the cricketdata.org API (api.cricapi.com/v1).

Rules this module enforces:
  - Only the backend ever calls the external API (never the browser).
  - Every call is logged with how many hits remain today.
  - If the API returns an error or the quota is exhausted, we raise
    a clear exception instead of silently returning bad data.
  - We never invent or modify data — what the API returns is what we store.

Endpoints used:
  GET /currentMatches   — live matches right now
  GET /matches          — scheduled + recent matches
  GET /series           — tournament/series list
  GET /series_info      — one series with its match list
  GET /match_info       — full scorecard for one match
  GET /players          — player search
  GET /playerStats      — career stats for one player
"""

import logging
from typing import Any

import httpx

from app.core.config import settings

log = logging.getLogger(__name__)


class CricketAPIError(Exception):
    """Raised when the cricket API returns an error or unexpected response."""
    pass


class CricketAPIClient:
    """
    Thin wrapper around the cricketdata.org REST API.
    Instantiate once and reuse — it creates one shared httpx client.
    """

    BASE_URL = settings.cricket_api_base_url

    def __init__(self):
        # httpx.Client with a 10-second timeout; raises on network errors
        self._http = httpx.Client(timeout=10.0)

    # ── Private helpers ──────────────────────────────────────────────────────

    def _get(self, endpoint: str, **params: Any) -> dict:
        """
        Make one GET request, inject the API key, and validate the response.
        Returns the parsed JSON dict on success; raises CricketAPIError on failure.
        """
        url = f"{self.BASE_URL}/{endpoint}"
        params["apikey"] = settings.cricket_api_key
        params.setdefault("offset", 0)

        try:
            response = self._http.get(url, params=params)
            response.raise_for_status()
        except httpx.TimeoutException:
            raise CricketAPIError(f"Request to {endpoint} timed out")
        except httpx.HTTPStatusError as exc:
            raise CricketAPIError(f"HTTP {exc.response.status_code} from {endpoint}")

        data = response.json()

        # Log quota usage so we know how close we are to the daily limit
        info = data.get("info", {})
        hits_used  = info.get("hitsUsed",  "?")
        hits_limit = info.get("hitsLimit", 100)
        log.info("CricketAPI %s — hits %s/%s", endpoint, hits_used, hits_limit)

        # Treat anything other than "success" as an error
        if data.get("status") != "success":
            msg = data.get("message") or data.get("reason") or "unknown error"
            raise CricketAPIError(f"API error on {endpoint}: {msg}")

        return data

    # ── Public methods — one per API endpoint ────────────────────────────────

    def get_current_matches(self) -> list[dict]:
        """
        Matches that are live right now.
        Returns a list of match dicts (may be empty outside match hours).
        """
        data = self._get("currentMatches")
        return data.get("data", [])

    def get_matches(self, offset: int = 0) -> list[dict]:
        """
        All recent + upcoming matches (paginated).
        Each page returns up to 25 matches.
        """
        data = self._get("matches", offset=offset)
        return data.get("data", [])

    def get_match_info(self, match_id: str) -> dict:
        """
        Full scorecard for one match — innings, batting, bowling breakdown.
        match_id is the API's own id string (e.g. "abc123-...").
        """
        data = self._get("match_info", id=match_id)
        return data.get("data", {})

    def get_series(self, offset: int = 0) -> list[dict]:
        """
        List of all series/tournaments (paginated).
        """
        data = self._get("series", offset=offset)
        return data.get("data", [])

    def get_series_info(self, series_id: str) -> dict:
        """
        One series with its full match list and points table (if available).
        """
        data = self._get("series_info", id=series_id)
        return data.get("data", {})

    def search_players(self, name: str, offset: int = 0) -> list[dict]:
        """
        Search players by name. Returns a list of matching player dicts.
        """
        data = self._get("players", search=name, offset=offset)
        return data.get("data", [])

    def get_player_info(self, player_id: str) -> dict:
        """
        Profile + career stats for one player.
        """
        data = self._get("players", id=player_id)
        return data.get("data", {})

    def close(self):
        """Release the underlying HTTP connection pool."""
        self._http.close()

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()


# Single shared instance used by all services
cricket_client = CricketAPIClient()
