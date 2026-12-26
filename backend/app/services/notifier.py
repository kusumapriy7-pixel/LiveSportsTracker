"""
notifier.py
───────────
Manages all active WebSocket connections and broadcasts score updates.

How it works:
  1. When a browser opens the home page or match detail page it connects
     to ws://localhost:8000/ws/live
  2. The ConnectionManager keeps a set of all active WebSocket objects
  3. The background ticker runs every 60 seconds, fetches live scores,
     detects changes, and broadcasts a JSON message to every connection
  4. Disconnected clients are silently removed

Message format sent to clients:
  {
    "type": "score_update",
    "matches": [ ...match objects... ],
    "changed_ids": ["abc123", "def456"],   // only matches whose score changed
    "timestamp": "2024-03-22T14:05:00Z"
  }

  {
    "type": "ping",
    "timestamp": "..."
  }
"""

import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Any

from fastapi import WebSocket

log = logging.getLogger(__name__)


class ConnectionManager:
    """Thread-safe registry of active WebSocket connections."""

    def __init__(self):
        self._connections: set[WebSocket] = set()

    async def connect(self, ws: WebSocket) -> None:
        await ws.accept()
        self._connections.add(ws)
        log.info("WS connected — total %d", len(self._connections))

    def disconnect(self, ws: WebSocket) -> None:
        self._connections.discard(ws)
        log.info("WS disconnected — total %d", len(self._connections))

    @property
    def count(self) -> int:
        return len(self._connections)

    async def broadcast(self, message: dict) -> None:
        """Send a JSON message to every connected client. Remove dead connections."""
        if not self._connections:
            return

        payload  = json.dumps(message, default=str)
        dead: set[WebSocket] = set()

        for ws in list(self._connections):
            try:
                await ws.send_text(payload)
            except Exception:
                dead.add(ws)

        for ws in dead:
            self.disconnect(ws)

    async def send_personal(self, ws: WebSocket, message: dict) -> None:
        """Send a JSON message to one specific client."""
        try:
            await ws.send_text(json.dumps(message, default=str))
        except Exception:
            self.disconnect(ws)


# Single shared instance used throughout the app
manager = ConnectionManager()


class LiveScoreTicker:
    """
    Background task that fetches live scores every 60 seconds and
    broadcasts changes to all connected WebSocket clients.

    Runs as an asyncio task started at app startup.
    Uses its own database session so it doesn't interfere with request sessions.
    """

    INTERVAL = 60  # seconds between polls

    def __init__(self):
        self._last_scores: dict[str, Any] = {}   # match_api_id → last score snapshot
        self._running = False
        self._task: asyncio.Task | None = None

    def start(self):
        """Schedule the ticker as a background asyncio task."""
        if not self._running:
            self._running = True
            self._task    = asyncio.create_task(self._run())
            log.info("LiveScoreTicker started")

    def stop(self):
        """Cancel the background task cleanly."""
        self._running = False
        if self._task:
            self._task.cancel()
            log.info("LiveScoreTicker stopped")

    async def _run(self):
        """Main loop — wait, poll, broadcast, repeat."""
        while self._running:
            try:
                await asyncio.sleep(self.INTERVAL)
                await self._tick()
            except asyncio.CancelledError:
                break
            except Exception as exc:
                log.error("Ticker error: %s", exc)

    async def _tick(self):
        """
        Fetch current live matches, detect score changes, broadcast.
        Skips entirely if no clients are connected (saves the API hit).
        Runs fetch in a thread executor so the sync DB/HTTP calls
        don't block the async event loop.
        """
        # Guard — skip API call when nobody is listening
        if manager.count == 0:
            log.debug("Ticker: no clients connected, skipping poll")
            return

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, self._fetch_live_scores)

        if result is None:
            return

        matches, changed_ids = result

        await manager.broadcast({
            "type":        "score_update",
            "matches":     matches,
            "changed_ids": changed_ids,
            "timestamp":   datetime.now(timezone.utc).isoformat(),
        })

        if changed_ids:
            log.info("Ticker: broadcasted %d matches (%d changed)", len(matches), len(changed_ids))

    def _fetch_live_scores(self):
        """
        Synchronous: open a DB session, call the API, detect changes.
        Returns (matches_list, changed_api_ids) or None on error.
        """
        from app.db.database import SessionLocal
        from app.services.sync_service import sync_current_matches
        from app.services.cricket_api import CricketAPIError

        db = SessionLocal()
        try:
            raw_matches = sync_current_matches(db)

            changed_ids = []
            for m in raw_matches:
                mid        = m.get("id", "")
                score_now  = json.dumps(m.get("score", []), sort_keys=True)
                score_prev = self._last_scores.get(mid)

                if score_prev != score_now:
                    changed_ids.append(mid)
                    self._last_scores[mid] = score_now

            return raw_matches, changed_ids

        except CricketAPIError as exc:
            log.warning("Ticker API error: %s", exc)
            return None
        except Exception as exc:
            log.error("Ticker DB error: %s", exc)
            return None
        finally:
            db.close()


# Single shared ticker instance
ticker = LiveScoreTicker()
