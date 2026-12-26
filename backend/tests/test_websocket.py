"""
test_websocket.py
─────────────────
Phase 6 tests — WebSocket endpoints and live score broadcaster.

We test:
  1. The /ws/live endpoint accepts a connection and sends a "connected" message
  2. The /ws/match/{id} endpoint does the same for a specific match
  3. ConnectionManager.broadcast sends to all connected clients
  4. ConnectionManager silently removes dead connections
  5. LiveScoreTicker detects score changes and broadcasts them
  6. Ticker skips the API call when no clients are connected

Run with:  pytest tests/test_websocket.py -v
"""

import asyncio
import json
from unittest.mock import patch, MagicMock, AsyncMock

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.services.notifier import ConnectionManager, LiveScoreTicker


# ── WebSocket route tests ─────────────────────────────────────────────────────

class TestWebSocketRoutes:

    def test_ws_live_connects_and_sends_welcome(self):
        """
        Connecting to /ws/live must yield a 'connected' message immediately.
        """
        client = TestClient(app)
        with client.websocket_connect("/ws/live") as ws:
            msg = json.loads(ws.receive_text())
            assert msg["type"] == "connected"
            assert "message" in msg
            assert "timestamp" in msg

    def test_ws_match_connects_with_match_id(self):
        """
        Connecting to /ws/match/{id} must include the match_id in the welcome message.
        """
        client = TestClient(app)
        with client.websocket_connect("/ws/match/test-match-123") as ws:
            msg = json.loads(ws.receive_text())
            assert msg["type"] == "connected"
            assert msg.get("match_id") == "test-match-123"

    def test_ws_live_receives_ping(self):
        """
        After 30 s the server sends a ping — we can't wait that long in tests,
        so we just verify the connection stays open and we can send/receive.
        """
        client = TestClient(app)
        with client.websocket_connect("/ws/live") as ws:
            # Receive the welcome message
            welcome = json.loads(ws.receive_text())
            assert welcome["type"] == "connected"
            # Send a pong — server should not crash
            ws.send_text(json.dumps({"type": "pong"}))


# ── ConnectionManager unit tests ──────────────────────────────────────────────

class TestConnectionManager:

    @pytest.mark.asyncio
    async def test_connect_and_count(self):
        """Manager tracks connected clients."""
        mgr = ConnectionManager()
        ws  = AsyncMock()
        await mgr.connect(ws)
        assert mgr.count == 1

    @pytest.mark.asyncio
    async def test_disconnect_removes_client(self):
        """Disconnecting reduces the count."""
        mgr = ConnectionManager()
        ws  = AsyncMock()
        await mgr.connect(ws)
        mgr.disconnect(ws)
        assert mgr.count == 0

    @pytest.mark.asyncio
    async def test_broadcast_sends_to_all(self):
        """broadcast() calls send_text on every connected client."""
        mgr = ConnectionManager()
        ws1, ws2 = AsyncMock(), AsyncMock()
        await mgr.connect(ws1)
        await mgr.connect(ws2)

        await mgr.broadcast({"type": "test", "value": 42})

        ws1.send_text.assert_called_once()
        ws2.send_text.assert_called_once()
        sent = json.loads(ws1.send_text.call_args[0][0])
        assert sent["type"] == "test"
        assert sent["value"] == 42

    @pytest.mark.asyncio
    async def test_broadcast_removes_dead_connections(self):
        """A client that raises on send_text is silently removed."""
        mgr = ConnectionManager()
        good = AsyncMock()
        dead = AsyncMock()
        dead.send_text.side_effect = Exception("connection closed")

        await mgr.connect(good)
        await mgr.connect(dead)
        assert mgr.count == 2

        await mgr.broadcast({"type": "test"})

        # Dead client should have been removed
        assert mgr.count == 1
        good.send_text.assert_called_once()

    @pytest.mark.asyncio
    async def test_broadcast_no_clients_is_safe(self):
        """Broadcasting with no clients connected must not raise."""
        mgr = ConnectionManager()
        await mgr.broadcast({"type": "test"})   # should not raise


# ── LiveScoreTicker unit tests ────────────────────────────────────────────────

class TestLiveScoreTicker:

    def test_ticker_skips_when_no_clients(self):
        """
        _fetch_live_scores is not called when manager has no connections.
        """
        ticker = LiveScoreTicker()
        ticker._running = True

        with patch("app.services.notifier.manager") as mock_mgr:
            mock_mgr.count = 0
            called = []
            ticker._fetch_live_scores = lambda: called.append(True)

            # Run _tick synchronously via a fresh event loop
            loop = asyncio.new_event_loop()
            loop.run_until_complete(ticker._tick())
            loop.close()

            assert not called, "_fetch_live_scores was called with no clients"

    def test_ticker_detects_score_change(self):
        """Ticker reports changed match IDs when scores differ from last poll."""
        ticker = LiveScoreTicker()
        match1 = {"id": "m1", "score": [{"r": 100, "w": 2, "o": 15.0}]}
        match2 = {"id": "m2", "score": [{"r": 50,  "w": 1, "o": 8.0}]}
        ticker._last_scores = {}

        # SessionLocal is imported inside _fetch_live_scores, so patch there
        mock_db = MagicMock()
        with patch("app.db.database.SessionLocal", return_value=mock_db), \
             patch("app.services.sync_service.sync_current_matches",
                   return_value=[match1, match2]):
            result = ticker._fetch_live_scores()

        assert result is not None
        matches, changed = result
        assert "m1" in changed
        assert "m2" in changed

    def test_ticker_no_change_means_empty_changed_list(self):
        """If scores have not changed since last poll, changed_ids is empty."""
        ticker = LiveScoreTicker()
        match  = {"id": "m1", "score": [{"r": 100, "w": 2, "o": 15.0}]}
        score_json = json.dumps(match["score"], sort_keys=True)
        ticker._last_scores = {"m1": score_json}

        mock_db = MagicMock()
        with patch("app.db.database.SessionLocal", return_value=mock_db), \
             patch("app.services.sync_service.sync_current_matches",
                   return_value=[match]):
            result = ticker._fetch_live_scores()

        assert result is not None
        _, changed = result
        assert changed == [], f"Expected no changes, got {changed}"
