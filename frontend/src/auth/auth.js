const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

export async function authRequest(endpoint, payload) {
  const response = await fetch(`${API_BASE}/api/auth/${endpoint}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Accept: "application/json" },
    body: JSON.stringify(payload),
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "Authentication request failed.");
  if (data.access_token) {
    localStorage.setItem("lifelens_token", data.access_token);
    localStorage.setItem("lifelens_user", JSON.stringify(data.user));
  }
  return data;
}
export function logout() {
  localStorage.removeItem("lifelens_token");
  localStorage.removeItem("lifelens_user");
}
export function getCurrentUser() {
  try { return JSON.parse(localStorage.getItem("lifelens_user") || "null"); }
  catch { return null; }
}
export function getAuthToken() { return localStorage.getItem("lifelens_token"); }
