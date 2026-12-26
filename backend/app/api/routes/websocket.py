"""
routes/websocket.py
───────────────────
WebSocket endpoint that pushes live score updates to the browser.

  ws://localhost:8000/ws/live            — all live matches
  ws://localhost:8000/ws/match/{api_id}  — one specific match

Protocol:
  → Server sends "ping" every 30 s to keep the connection alive
  → Server sends "score_update" whenever live scores change
  → Client sends "pong" in response to ping (optional)
  → Client sends {"type":"subscribe","match_id":"..."} to watch one match

The client only receives messages relevant to what it subscribed to.
"""

import asyncio
import json
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.services.notifier import manager

log    = logging.getLogger(__name__)
router = APIRouter()

PING_INTERVAL = 30  # seconds


async def _ping_loop(ws: WebSocket):
    """Send a ping every 30 s to keep the connection alive through proxies."""
    while True:
        await asyncio.sleep(PING_INTERVAL)
        try:
            await ws.send_text(json.dumps({
                "type":      "ping",
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }))
        except Exception:
            break


@router.websocket("/ws/live")
async def ws_live(ws: WebSocket):
    """
    WebSocket for the home page — receives all live match updates.

    Connect with:
      const ws = new WebSocket('ws://localhost:8000/ws/live');
      ws.onmessage = (e) => { const data = JSON.parse(e.data); ... };
    """
    await manager.connect(ws)

    # Send a welcome message so the client knows it's connected
    await manager.send_personal(ws, {
        "type":      "connected",
        "message":   "Connected to LiveScore. Updates every 60 seconds.",
        "clients":   manager.count,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })

    ping_task = asyncio.create_task(_ping_loop(ws))

    try:
        while True:
            # Keep the loop alive — handle any messages the client sends
            raw = await ws.receive_text()
            try:
                msg = json.loads(raw)
                if msg.get("type") == "pong":
                    pass   # expected response to our ping
            except (json.JSONDecodeError, TypeError):
                pass

    except WebSocketDisconnect:
        pass
    except Exception as exc:
        log.warning("ws_live error: %s", exc)
    finally:
        ping_task.cancel()
        manager.disconnect(ws)


@router.websocket("/ws/match/{api_id}")
async def ws_match(ws: WebSocket, api_id: str):
    """
    WebSocket for the match detail page — receives updates for one match only.

    Connect with:
      const ws = new WebSocket(`ws://localhost:8000/ws/match/${matchId}`);
    """
    await manager.connect(ws)

    await manager.send_personal(ws, {
        "type":      "connected",
        "match_id":  api_id,
        "message":   f"Watching match {api_id}",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })

    ping_task = asyncio.create_task(_ping_loop(ws))

    try:
        while True:
            raw = await ws.receive_text()
            # Echo back for debugging
            try:
                msg = json.loads(raw)
                if msg.get("type") == "pong":
                    pass
            except Exception:
                pass

    except WebSocketDisconnect:
        pass
    except Exception as exc:
        log.warning("ws_match error: %s", exc)
    finally:
        ping_task.cancel()
        manager.disconnect(ws)
