/**
 * live.js
 * ───────
 * WebSocket client for real-time score updates.
 *
 * Usage — home page (all live matches):
 *   import { LiveClient } from './live.js';
 *   const client = new LiveClient();
 *   client.onScoreUpdate((matches, changedIds) => { ... });
 *   client.connect();
 *
 * Usage — match detail page (one match):
 *   const client = new LiveClient(matchId);
 *   client.onScoreUpdate((matches, changedIds) => { ... });
 *   client.connect();
 *
 * The client reconnects automatically if the connection drops.
 */

const WS_BASE = `ws://${window.location.host}`;

export class LiveClient {
  /**
   * @param {string|null} matchId  Pass a match api_id to watch one match,
   *                               or null to watch all live matches.
   */
  constructor(matchId = null) {
    this._matchId        = matchId;
    this._ws             = null;
    this._reconnectDelay = 3000;    // ms before reconnect attempt
    this._maxDelay       = 30000;   // cap at 30 s
    this._stopped        = false;
    this._onUpdate       = null;    // callback set by caller
    this._onStatusChange = null;    // callback for connection status
  }

  /** Register the callback that fires when scores change. */
  onScoreUpdate(fn) {
    this._onUpdate = fn;
    return this;
  }

  /** Register a callback for connection state changes: "connected"|"disconnected"|"reconnecting" */
  onStatus(fn) {
    this._onStatusChange = fn;
    return this;
  }

  connect() {
    if (this._stopped) return;

    const url = this._matchId
      ? `${WS_BASE}/ws/match/${this._matchId}`
      : `${WS_BASE}/ws/live`;

    try {
      this._ws = new WebSocket(url);
    } catch (err) {
      this._scheduleReconnect();
      return;
    }

    this._ws.onopen = () => {
      this._reconnectDelay = 3000;   // reset backoff on success
      this._emit('connected');
    };

    this._ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);
        this._handle(msg);
      } catch (err) {
        console.warn('[LiveClient] bad message:', err);
      }
    };

    this._ws.onclose = () => {
      this._emit('disconnected');
      if (!this._stopped) this._scheduleReconnect();
    };

    this._ws.onerror = () => {
      // onerror is always followed by onclose, so reconnect happens there
    };
  }

  disconnect() {
    this._stopped = true;
    if (this._ws) {
      this._ws.close();
      this._ws = null;
    }
  }

  _handle(msg) {
    switch (msg.type) {
      case 'connected':
        // Server confirmed connection — nothing to do
        break;

      case 'score_update':
        if (this._onUpdate) {
          this._onUpdate(msg.matches || [], msg.changed_ids || [], msg.timestamp);
        }
        break;

      case 'ping':
        // Reply with pong to keep connection alive
        if (this._ws && this._ws.readyState === WebSocket.OPEN) {
          this._ws.send(JSON.stringify({ type: 'pong' }));
        }
        break;

      default:
        break;
    }
  }

  _scheduleReconnect() {
    this._emit('reconnecting');
    setTimeout(() => {
      if (!this._stopped) {
        this._reconnectDelay = Math.min(this._reconnectDelay * 1.5, this._maxDelay);
        this.connect();
      }
    }, this._reconnectDelay);
  }

  _emit(status) {
    if (this._onStatusChange) this._onStatusChange(status);
  }
}
