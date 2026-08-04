// Thin fetch wrapper around the FastAPI backend.
//
// In dev, relative /api/... URLs are proxied to http://localhost:8000 by
// vite.config.js. For a production build, set VITE_API_BASE to the
// backend's public URL (and set FRONTEND_ORIGIN on the backend to match
// this app's origin, so CORS allows it).
const API_BASE = import.meta.env.VITE_API_BASE || "";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || JSON.stringify(body);
    } catch {
      // ignore -- non-JSON error body
    }
    throw new Error(detail);
  }
  return res.json();
}

export function startRun(userRequest) {
  return request("/api/runs", {
    method: "POST",
    body: JSON.stringify({ user_request: userRequest }),
  });
}

export function approveRun(threadId, approved, feedback) {
  return request(`/api/runs/${threadId}/approve`, {
    method: "POST",
    body: JSON.stringify({ approved, feedback }),
  });
}

export function getRun(threadId) {
  return request(`/api/runs/${threadId}`);
}

export function getHistory(limit = 20) {
  return request(`/api/history?limit=${limit}`);
}

export function reportDownloadUrl(threadId, format) {
  return `${API_BASE}/api/runs/${threadId}/report.${format}`;
}

export { API_BASE };
