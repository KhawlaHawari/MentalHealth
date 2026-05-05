const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

const AUTH_STORAGE_KEY = "healthai_auth_session";

export function loadAuthSession() {
  try {
    const raw = localStorage.getItem(AUTH_STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

export function saveAuthSession(session) {
  localStorage.setItem(AUTH_STORAGE_KEY, JSON.stringify(session));
}

export function clearAuthSession() {
  localStorage.removeItem(AUTH_STORAGE_KEY);
}

async function authRequest(path, payload) {
  const response = await fetch(`${API_BASE}/api/auth/${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || data.email?.[0] || data.organization_name?.[0] || "Authentication failed.");
  }

  return data;
}

export async function registerAccount(payload) {
  return authRequest("register", payload);
}

export async function loginAccount(payload) {
  return authRequest("login", payload);
}

export async function fetchCurrentUser(token) {
  const response = await fetch(`${API_BASE}/api/auth/me`, {
    headers: { Authorization: `Token ${token}` },
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || "Session expired.");
  }
  return data.user;
}

export async function logoutAccount(token) {
  await fetch(`${API_BASE}/api/auth/logout`, {
    method: "POST",
    headers: { Authorization: `Token ${token}` },
  }).catch(() => null);
}