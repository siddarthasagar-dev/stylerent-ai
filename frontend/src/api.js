const API_BASE = "";

export function getStoredToken() {
  return localStorage.getItem("stylerent_token") || "";
}

export function setStoredToken(token) {
  if (token) {
    localStorage.setItem("stylerent_token", token);
  } else {
    localStorage.removeItem("stylerent_token");
  }
}

async function request(path, options = {}) {
  const token = getStoredToken();
  const headers = { ...(options.headers || {}) };
  if (!(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  const contentType = res.headers.get("content-type") || "";
  if (!contentType.includes("application/json")) {
    throw new Error(`Unexpected response from ${path} (${res.status})`);
  }
  const data = await res.json();
  if (!res.ok) {
    throw new Error(data.detail || `Request failed (${res.status})`);
  }
  return data;
}

export const api = {
  login: (email, password) =>
    request("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  register: (payload) =>
    request("/api/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getMe: () => request("/api/users/me"),
  updateMeasurements: (payload) =>
    request("/api/users/me/measurements", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),

  getProducts: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return request(`/api/products${qs ? `?${qs}` : ""}`);
  },
  getProductDetail: (id) => request(`/api/products/${id}`),
  createProduct: (payload) =>
    request("/api/products", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  searchRecommendations: (payload) =>
    request("/api/recommendations/search", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  recommendSize: (payload) =>
    request("/api/recommendations/size", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getCompleteOutfit: (productId, occasion, rentalDays = 3) => {
    const p = new URLSearchParams({ rental_days: String(rentalDays) });
    if (productId) p.set("product_id", String(productId));
    if (occasion) p.set("occasion", occasion);
    return request(`/api/recommendations/outfit?${p.toString()}`);
  },
  imageSearch: (file, textDelta = "", rentalDays = 3) => {
    const fd = new FormData();
    fd.append("image", file);
    fd.append("text_delta", textDelta);
    fd.append("rental_days", String(rentalDays));
    return request("/api/recommendations/image-search", {
      method: "POST",
      body: fd,
    });
  },
  getAlternatives: (productId, maxBudget, size, rentalDays = 3) => {
    const p = new URLSearchParams({ rental_days: String(rentalDays) });
    if (maxBudget) p.set("max_budget", String(maxBudget));
    if (size && size !== "All") p.set("size", size);
    return request(`/api/recommendations/alternatives/${productId}?${p.toString()}`);
  },

  getBookings: () => request("/api/bookings"),
  createBooking: (payload) =>
    request("/api/bookings", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  cancelBooking: (id) =>
    request(`/api/bookings/${id}/cancel`, { method: "POST" }),

  getWishlist: () => request("/api/wishlist"),
  toggleWishlist: (productId) =>
    request(`/api/wishlist/${productId}`, { method: "POST" }),

  submitReview: (payload) =>
    request("/api/reviews", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  recordFeedback: (productId, actionType, sessionId = "web-session") =>
    request("/api/session/feedback", {
      method: "POST",
      body: JSON.stringify({ product_id: productId, action_type: actionType, session_id: sessionId }),
    }),

  stylistChat: (payload) =>
    request("/api/stylist/chat", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getAdminReports: () => request("/api/admin/reports"),
};
