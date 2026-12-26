/**
 * api.js
 * ──────
 * Thin wrapper around fetch() that:
 *   - Points every request at our FastAPI backend
 *   - Automatically attaches the JWT token from localStorage
 *   - Returns parsed JSON on success
 *   - Throws a clear Error on HTTP errors
 *
 * Usage:
 *   import { api } from './api.js';
 *   const data = await api.get('/matches/live');
 *   const user = await api.post('/auth/login', { username, password });
 */

// When served by FastAPI, use a relative URL so it works on any host.
// Falls back to localhost for direct file:// opening during development.
const BASE_URL = window.location.port === '8000' || window.location.hostname !== ''
  ? '/api'
  : 'http://127.0.0.1:8000/api';

/** Read the stored token (null if not logged in). */
function getToken() {
  return localStorage.getItem('lst_token');
}

/** Build the Authorization header if a token exists. */
function authHeaders() {
  const token = getToken();
  return token ? { 'Authorization': `Bearer ${token}` } : {};
}

/**
 * Core fetch wrapper.
 * @param {string} path   - e.g. '/matches/live'
 * @param {object} options - fetch options (method, body, etc.)
 */
async function request(path, options = {}) {
  const url = `${BASE_URL}${path}`;
  const headers = {
    'Content-Type': 'application/json',
    ...authHeaders(),
    ...(options.headers || {}),
  };

  const response = await fetch(url, { ...options, headers });

  // Parse body regardless — error responses also carry JSON
  let data;
  try {
    data = await response.json();
  } catch {
    data = null;
  }

  if (!response.ok) {
    const message = data?.detail || `HTTP ${response.status}`;
    const err = new Error(message);
    err.status = response.status;
    err.data   = data;
    throw err;
  }

  return data;
}

export const api = {
  get:    (path, params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return request(qs ? `${path}?${qs}` : path);
  },
  post:   (path, body) => request(path, { method: 'POST',   body: JSON.stringify(body) }),
  put:    (path, body) => request(path, { method: 'PUT',    body: JSON.stringify(body) }),
  delete: (path)       => request(path, { method: 'DELETE' }),
};
