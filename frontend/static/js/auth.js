/**
 * auth.js
 * ───────
 * Authentication state helpers — login, logout, token storage,
 * and updating the nav UI to show the right links.
 *
 * Token is stored in localStorage under 'lst_token'.
 * User profile is stored under 'lst_user' as JSON.
 */

export function saveSession(token, user) {
  localStorage.setItem('lst_token', token);
  localStorage.setItem('lst_user', JSON.stringify(user));
  updateNavAuth();
}

export function clearSession() {
  localStorage.removeItem('lst_token');
  localStorage.removeItem('lst_user');
  updateNavAuth();
}

export function isLoggedIn() {
  return !!localStorage.getItem('lst_token');
}

export function getUser() {
  try {
    return JSON.parse(localStorage.getItem('lst_user')) || null;
  } catch {
    return null;
  }
}

/**
 * Updates the navbar to show either:
 *   - "Login" button  (logged out)
 *   - Username + "Logout" (logged in)
 */
export function updateNavAuth() {
  const authArea = document.getElementById('nav-auth');
  if (!authArea) return;

  if (isLoggedIn()) {
    const user = getUser();
    authArea.innerHTML = `
      <a href="/my-teams.html" class="btn btn-ghost btn-sm">
        ⭐ My Teams
      </a>
      <span class="text-muted text-sm">${user?.username || ''}</span>
      <button class="btn btn-ghost btn-sm" onclick="logout()">Logout</button>
    `;
  } else {
    authArea.innerHTML = `
      <a href="/login.html" class="btn btn-primary btn-sm">Login</a>
    `;
  }
}

/** Called from navbar logout button. */
window.logout = function () {
  clearSession();
  window.location.href = '/index.html';
};
