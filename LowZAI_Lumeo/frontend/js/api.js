/* LowZAI API Client (Pure Vanilla JS) */

(function () {
  const isSameFastApiOrigin =
    window.location.protocol.startsWith("http") &&
    window.location.port === "8000";

  const API_BASE = isSameFastApiOrigin
    ? window.location.origin
    : "http://localhost:8000";
  const API_V1 = `${API_BASE}/api/v1`;

  const TOKEN_KEY = "lowzai_lumeo_token";
  const USER_KEY = "lowzai_lumeo_user";

  function getToken() {
    return localStorage.getItem(TOKEN_KEY);
  }

  function getUser() {
    try {
      const raw = localStorage.getItem(USER_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  }

  function saveSession(authData) {
    localStorage.setItem(TOKEN_KEY, authData.access_token);
    localStorage.setItem(USER_KEY, JSON.stringify(authData.user));
  }

  function clearSession() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  }

  async function request(path, options = {}, absolute = false) {
    const token = getToken();
    const headers = {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    };
    if (token) {
      headers.Authorization = `Bearer ${token}`;
    }

    const url = absolute ? `${API_BASE}${path}` : `${API_V1}${path}`;
    const res = await fetch(url, { ...options, headers });
    if (!res.ok) {
      const body = await res.json().catch(() => ({}));
      throw new Error(body.detail || `Request failed (${res.status})`);
    }
    return res.json();
  }

  window.LowZAIApi = {
    getUser,
    saveSession,
    clearSession,
    health: () => request("/health", {}, true),
    signup: (payload) =>
      request("/auth/signup", { method: "POST", body: JSON.stringify(payload) }),
    login: (payload) =>
      request("/auth/login", { method: "POST", body: JSON.stringify(payload) }),
    askQuestion: (payload) =>
      request("/chat/ask", { method: "POST", body: JSON.stringify(payload) }),
    getHistory: (limit = 25) => request(`/chat/history?limit=${limit}`),
    getTrafficCategories: () => request("/traffic/categories"),
    getTrafficLaws: (params = {}) => {
      const qs = new URLSearchParams();
      Object.entries(params).forEach(([k, v]) => {
        if (v && v !== "All") qs.set(k, v);
      });
      return request(`/traffic/laws${qs.toString() ? `?${qs}` : ""}`);
    },
    getIndianCategories: () => request("/laws/categories"),
    searchLaws: (params = {}) => {
      const qs = new URLSearchParams();
      Object.entries(params).forEach(([k, v]) => {
        if (v) qs.set(k, v);
      });
      return request(`/laws/search${qs.toString() ? `?${qs}` : ""}`);
    },
    getInventory: () => request("/laws/inventory"),
  };
})();
