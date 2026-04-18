const API_BASE = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json") ? await response.json() : await response.text();

  if (!response.ok) {
    const message = typeof data === "string" ? data : data.error || JSON.stringify(data);
    throw new Error(message || "Request failed");
  }

  return data;
}

export function getBooks(query = "") {
  const suffix = query ? `?search=${encodeURIComponent(query)}` : "";
  return request(`/books/${suffix}`);
}

export function getBook(bookId) {
  return request(`/books/${bookId}/`);
}

export function getRecommendations(bookId) {
  return request(`/books/${bookId}/recommendations/`);
}

export function getStats() {
  return request("/stats/");
}

export function getChatHistory(sessionId = "default") {
  return request(`/chat-history/?session_id=${encodeURIComponent(sessionId)}`);
}

export function loadSamples() {
  return request("/books/load_samples/", { method: "POST" });
}

export function uploadBook(payload) {
  return request("/books/upload/", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function askQuestion(payload) {
  return request("/ask/", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

