const API_BASE = import.meta.env.VITE_API_URL || "/api";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...options.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Request failed: ${res.status}`);
  }
  return res.json();
}

export function submitTicket(rawMessage) {
  return request("/tickets/", {
    method: "POST",
    body: JSON.stringify({ raw_message: rawMessage }),
  });
}

export function submitBatch(messages) {
  return request("/tickets/batch", {
    method: "POST",
    body: JSON.stringify({ messages }),
  });
}

export function listTickets(params = {}) {
  const query = new URLSearchParams();
  if (params.status) query.set("status", params.status);
  if (params.category) query.set("category", params.category);
  const qs = query.toString();
  return request(`/tickets/${qs ? `?${qs}` : ""}`);
}

export function getTicket(id) {
  return request(`/tickets/${id}`);
}

export function updateTicketStatus(id, status) {
  return request(`/tickets/${id}/status`, {
    method: "PATCH",
    body: JSON.stringify({ status }),
  });
}
