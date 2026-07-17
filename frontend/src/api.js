const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:8000";

async function handle(res) {
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed: ${res.status}`);
  }
  return res.json();
}

export async function fetchSymptoms() {
  const res = await fetch(`${API_BASE}/api/symptoms`);
  return handle(res);
}

export async function fetchCities() {
  const res = await fetch(`${API_BASE}/api/cities`);
  return handle(res);
}

export async function predict(symptoms, city) {
  const res = await fetch(`${API_BASE}/api/predict`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ symptoms, city: city || null }),
  });
  return handle(res);
}
