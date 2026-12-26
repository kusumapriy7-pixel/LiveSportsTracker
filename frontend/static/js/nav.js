/**
 * nav.js
 * ──────
 * Injects the navbar HTML and wires up theme + mobile menu.
 * Include this script on every page — it runs automatically.
 */

import { initTheme, toggleTheme, initMobileMenu } from './utils.js';
import { updateNavAuth } from './auth.js';

const NAV_HTML = `
<nav class="navbar" role="navigation" aria-label="Main navigation">
  <div class="container">
    <a href="/index.html" class="nav-logo" aria-label="Live Sports Tracker home">
      <span class="logo-dot" aria-hidden="true"></span>
      LiveScore
    </a>

    <ul class="nav-links" role="list">
      <li><a href="/index.html"     data-page="home">Home</a></li>
      <li><a href="/schedule.html"  data-page="schedule">Schedule</a></li>
      <li><a href="/standings.html" data-page="standings">Standings</a></li>
      <li><a href="/search.html"    data-page="search">Search</a></li>
    </ul>

    <div class="nav-actions">
      <button id="theme-toggle" class="theme-toggle" onclick="window._toggleTheme()"
        aria-label="Toggle dark/light mode" title="Toggle theme">🌙</button>
      <!-- Notification bell — populated by live.js -->
      <div style="position:relative" id="notif-wrap">
        <button class="notif-bell" id="notif-bell" onclick="window._toggleNotifPanel()"
          aria-label="Score notifications" aria-haspopup="true" aria-expanded="false">
          🔔
        </button>
        <div class="notif-panel hidden" id="notif-panel" role="dialog" aria-label="Notifications">
          <div class="notif-panel-header">
            <span>Score Updates</span>
            <button onclick="window._clearNotifs()" style="background:none;border:none;color:var(--text-muted);font-size:var(--text-xs);cursor:pointer">Clear all</button>
          </div>
          <div id="notif-list">
            <div class="empty-state" style="padding:var(--space-5)">
              <div style="font-size:1.5rem">🔔</div>
              <p style="font-size:var(--text-xs);color:var(--text-muted)">No updates yet</p>
            </div>
          </div>
        </div>
      </div>
      <div id="nav-auth"></div>
      <button class="nav-toggle" id="nav-toggle" aria-label="Open menu" aria-expanded="false">
        <span></span><span></span><span></span>
      </button>
    </div>
  </div>
</nav>

<!-- Mobile drawer -->
<div class="mobile-menu" id="mobile-menu" role="dialog" aria-modal="true" aria-label="Navigation menu">
  <div class="mobile-menu-panel">
    <button class="mobile-menu-close" id="mobile-menu-close" aria-label="Close menu">✕</button>
    <a href="/index.html">🏠 Home</a>
    <a href="/schedule.html">📅 Schedule</a>
    <a href="/standings.html">🏆 Standings</a>
    <a href="/search.html">🔍 Search</a>
    <a href="/my-teams.html">⭐ My Teams</a>
    <a href="/login.html">👤 Login / Register</a>
  </div>
</div>
`;

// Inject navbar as first child of body
document.addEventListener('DOMContentLoaded', () => {
  const wrapper = document.createElement('div');
  wrapper.innerHTML = NAV_HTML;
  document.body.insertBefore(wrapper, document.body.firstChild);

  // Highlight the current page link
  const page = document.body.dataset.page;
  if (page) {
    document.querySelectorAll(`[data-page="${page}"]`).forEach(el => el.classList.add('active'));
  }

  initTheme();
  initMobileMenu();
  updateNavAuth();
});

// Expose toggleTheme globally for the button onclick
window._toggleTheme = toggleTheme;

// ── Notification panel ────────────────────────────────────────────────────────
let _notifCount = 0;

window._toggleNotifPanel = function () {
  const panel = document.getElementById('notif-panel');
  const bell  = document.getElementById('notif-bell');
  if (!panel) return;
  const open = !panel.classList.contains('hidden');
  panel.classList.toggle('hidden', open);
  bell.setAttribute('aria-expanded', String(!open));
  if (!open) {
    // Clear badge when panel is opened
    _notifCount = 0;
    _updateBadge();
  }
};

window._clearNotifs = function () {
  const list = document.getElementById('notif-list');
  if (list) list.innerHTML = `
    <div class="empty-state" style="padding:var(--space-5)">
      <div style="font-size:1.5rem">🔔</div>
      <p style="font-size:var(--text-xs);color:var(--text-muted)">No updates yet</p>
    </div>`;
  _notifCount = 0;
  _updateBadge();
};

/** Called by live.js when a score update arrives. */
window._addNotification = function (match, timestamp) {
  const list = document.getElementById('notif-list');
  if (!list) return;

  // Remove empty state
  if (list.querySelector('.empty-state')) list.innerHTML = '';

  const time = timestamp ? new Date(timestamp).toLocaleTimeString([], { hour:'2-digit', minute:'2-digit' }) : '';
  const score = match.score?.[0];
  const scoreText = score ? `${score.inning?.split(' ')[0] || ''} ${score.r}/${score.w} (${score.o} ov)` : '';

  const item = document.createElement('div');
  item.className = 'notif-item';
  item.innerHTML = `
    <div class="notif-item-title">${match.name || 'Live match'}</div>
    ${scoreText ? `<div class="notif-item-score">${scoreText}</div>` : ''}
    <div class="notif-item-time">${time}</div>
  `;
  item.onclick = () => { window.location.href = `/match.html?id=${match.id}`; };

  // Insert at top
  list.insertBefore(item, list.firstChild);

  // Keep only last 10
  while (list.children.length > 10) list.removeChild(list.lastChild);

  // If panel is closed, increment badge
  const panel = document.getElementById('notif-panel');
  if (panel?.classList.contains('hidden')) {
    _notifCount++;
    _updateBadge();
  }
};

function _updateBadge() {
  const bell = document.getElementById('notif-bell');
  if (!bell) return;
  let badge = bell.querySelector('.notif-badge');
  if (_notifCount > 0) {
    if (!badge) {
      badge = document.createElement('span');
      badge.className = 'notif-badge';
      bell.appendChild(badge);
    }
    badge.textContent = _notifCount > 9 ? '9+' : _notifCount;
  } else {
    badge?.remove();
  }
}

// Close notification panel when clicking outside
document.addEventListener('click', (e) => {
  const wrap = document.getElementById('notif-wrap');
  if (wrap && !wrap.contains(e.target)) {
    document.getElementById('notif-panel')?.classList.add('hidden');
    document.getElementById('notif-bell')?.setAttribute('aria-expanded', 'false');
  }
});
