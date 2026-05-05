const API_BASE = import.meta.env.VITE_API_URL || "/api";

async function request(path) {
  const res = await fetch(`${API_BASE}${path}`);
  if (!res.ok) throw new Error(`Request failed: ${res.status}`);
  return res.json();
}

export function getAnalyticsSummary() {
  return request("/analytics/summary");
}

export function getExperiments() {
  return request("/analytics/experiments");
}

export function getExperimentsSummary() {
  return request("/analytics/experiments/summary");
}
