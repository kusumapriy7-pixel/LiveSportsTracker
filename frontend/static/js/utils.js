/**
 * utils.js
 * ────────
 * Small helper functions used across all pages.
 */

/**
 * Format a UTC datetime string as a readable local time.
 * e.g. "2024-03-22T14:00:00Z" → "22 Mar · 7:30 PM"
 */
export function formatMatchTime(isoString) {
  if (!isoString) return 'TBC';
  try {
    const d = new Date(isoString);
    return d.toLocaleString(undefined, {
      day: 'numeric', month: 'short',
      hour: '2-digit', minute: '2-digit',
    });
  } catch {
    return isoString;
  }
}

/**
 * Returns "X seconds/minutes/hours ago" or "in X minutes" etc.
 */
export function timeAgo(isoString) {
  if (!isoString) return '';
  const diff = (Date.now() - new Date(isoString).getTime()) / 1000;
  if (diff < 60)   return `${Math.round(diff)}s ago`;
  if (diff < 3600) return `${Math.round(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.round(diff / 3600)}h ago`;
  return `${Math.round(diff / 86400)}d ago`;
}

/**
 * Returns a 2-letter abbreviation for a team name.
 * e.g. "Mumbai Indians" → "MI"
 */
export function teamInitials(name = '') {
  const words = name.trim().split(/\s+/);
  if (words.length === 1) return words[0].slice(0, 2).toUpperCase();
  return (words[0][0] + words[words.length - 1][0]).toUpperCase();
}

/**
 * Build a skeleton loader HTML — repeated placeholder cards.
 * @param {number} count
 * @param {string} [extraClass]
 */
export function skeletonCards(count = 3, extraClass = '') {
  return Array.from({ length: count }, () => `
    <div class="card card-body ${extraClass}" aria-hidden="true">
      <div class="skeleton skeleton-title"></div>
      <div class="skeleton skeleton-text" style="width:80%"></div>
      <div class="skeleton skeleton-text" style="width:60%"></div>
      <div class="skeleton skeleton-text" style="width:40%"></div>
    </div>
  `).join('');
}

/**
 * Build an empty-state HTML block.
 */
export function emptyState(icon, title, body, actionHtml = '') {
  return `
    <div class="empty-state" role="status">
      <div class="empty-state-icon" aria-hidden="true">${icon}</div>
      <h3>${title}</h3>
      <p>${body}</p>
      ${actionHtml}
    </div>
  `;
}

/**
 * Build an error-state HTML block.
 */
export function errorState(message, retryFn = null) {
  const retryBtn = retryFn
    ? `<button class="btn btn-ghost btn-sm" onclick="(${retryFn.toString()})()">Try again</button>`
    : '';
  return `
    <div class="error-state" role="alert">
      <div style="font-size:2rem" aria-hidden="true">⚠️</div>
      <h3>Something went wrong</h3>
      <p>${message}</p>
      ${retryBtn}
    </div>
  `;
}

/**
 * Render one match card as HTML.
 * Used on Home, Schedule and My Teams pages.
 */
export function matchCardHTML(match) {
  const state = match.match_state || 'scheduled';
  const t1    = match.team1 || {};
  const t2    = match.team2 || {};
  const score = match.score_data?.score;

  const scoreText = score && score.length
    ? score.map(s => `${s.inning?.split(' ')[0] || ''} ${s.r}/${s.w} (${s.o})`).join(' | ')
    : (state === 'scheduled' ? formatMatchTime(match.date_time_gmt) : match.status || '');

  const logo = (team) => team.logo_url
    ? `<img src="${team.logo_url}" alt="${team.name}" loading="lazy">`
    : `<span>${teamInitials(team.name || '')}</span>`;

  return `
    <article class="match-card ${state}" role="button" tabindex="0"
      onclick="location.href='match.html?id=${match.api_id}'"
      onkeydown="if(event.key==='Enter')location.href='match.html?id=${match.api_id}'"
      aria-label="${match.name}">
      <div class="match-meta">
        <span class="match-type-badge">${(match.match_type || 'cricket').toUpperCase()}</span>
        <span class="status-badge ${state}">
          ${state === 'live' ? '● LIVE' : state === 'scheduled' ? '◷ Upcoming' : '✓ Done'}
        </span>
      </div>
      <div class="teams-row">
        <div class="team-info">
          <div class="team-logo">${logo(t1)}</div>
          <span class="team-name">${t1.short_name || t1.name || 'TBA'}</span>
        </div>
        <div class="score-center">
          <span class="score-vs">VS</span>
          ${scoreText ? `<span class="score-text">${scoreText}</span>` : ''}
        </div>
        <div class="team-info away">
          <div class="team-logo">${logo(t2)}</div>
          <span class="team-name">${t2.short_name || t2.name || 'TBA'}</span>
        </div>
      </div>
      <div class="match-footer">
        <svg width="12" height="12" viewBox="0 0 16 16" fill="currentColor">
          <path d="M8 1a7 7 0 100 14A7 7 0 008 1zm0 1.5a5.5 5.5 0 110 11 5.5 5.5 0 010-11zM7.25 4v4.25l3.5 2.1.75-1.23-2.75-1.65V4H7.25z"/>
        </svg>
        ${match.venue ? `<span>${match.venue}</span> ·` : ''}
        <span>${formatMatchTime(match.date_time_gmt)}</span>
      </div>
    </article>
  `;
}

/**
 * Theme toggle — dark/light mode.
 * Reads/writes to localStorage so it persists across pages.
 */
export function initTheme() {
  const saved = localStorage.getItem('lst_theme') || 'dark';
  document.documentElement.setAttribute('data-theme', saved);
  updateThemeButton(saved);
}

export function toggleTheme() {
  const current = document.documentElement.getAttribute('data-theme') || 'dark';
  const next    = current === 'dark' ? 'light' : 'dark';
  document.documentElement.setAttribute('data-theme', next);
  localStorage.setItem('lst_theme', next);
  updateThemeButton(next);
}

function updateThemeButton(theme) {
  const btn = document.getElementById('theme-toggle');
  if (btn) btn.textContent = theme === 'dark' ? '☀️' : '🌙';
}

/** Mobile menu toggle. */
export function initMobileMenu() {
  const toggle = document.getElementById('nav-toggle');
  const menu   = document.getElementById('mobile-menu');
  const close  = document.getElementById('mobile-menu-close');
  if (!toggle || !menu) return;

  toggle.addEventListener('click', () => menu.classList.add('open'));
  close?.addEventListener('click',  () => menu.classList.remove('open'));
  menu.addEventListener('click', (e) => {
    if (e.target === menu) menu.classList.remove('open');
  });
}
