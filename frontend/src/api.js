// Small client for the CourseMate REST API.

const TOKEN_KEY = "coursemate_token";

export function getToken() {
  try {
    return localStorage.getItem(TOKEN_KEY);
  } catch {
    return null;
  }
}

export function setToken(token) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    else localStorage.removeItem(TOKEN_KEY);
  } catch {
    /* storage not available: the user will need to log in again */
  }
}

async function request(path, { method = "GET", body, form, raw } = {}) {
  const headers = {};
  const token = getToken();
  if (token) headers.Authorization = `Bearer ${token}`;
  let payload;
  if (form) payload = form;
  else if (raw) {
    payload = raw;
    headers["Content-Type"] = "application/x-www-form-urlencoded";
  } else if (body !== undefined) {
    payload = JSON.stringify(body);
    headers["Content-Type"] = "application/json";
  }
  const res = await fetch(`/api${path}`, { method, headers, body: payload });
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = Array.isArray(data.detail)
      ? data.detail.map((d) => d.msg).join(", ")
      : data.detail;
    const err = new Error(detail || `Error ${res.status}`);
    err.status = res.status;
    throw err;
  }
  return data;
}

export const api = {
  login: (email, password) =>
    request("/auth/login", {
      method: "POST",
      raw: new URLSearchParams({ username: email, password }).toString(),
    }),
  register: (email, password, full_name) =>
    request("/auth/register", { method: "POST", body: { email, password, full_name } }),
  me: () => request("/auth/me"),
  courses: () => request("/courses"),
  createCourse: (name, description) =>
    request("/courses", { method: "POST", body: { name, description } }),
  documents: (courseId) => request(`/courses/${courseId}/documents`),
  upload: (courseId, file) => {
    const form = new FormData();
    form.append("file", file);
    return request(`/courses/${courseId}/documents`, { method: "POST", form });
  },
  reindex: (courseId, docId) =>
    request(`/courses/${courseId}/documents/${docId}/reindex`, { method: "POST" }),
  removeDocument: (courseId, docId) =>
    request(`/courses/${courseId}/documents/${docId}`, { method: "DELETE" }),
  ask: (courseId, question) =>
    request(`/courses/${courseId}/ask`, { method: "POST", body: { question } }),
  feedback: (interactionId, useful) =>
    request(`/interactions/${interactionId}/feedback`, { method: "POST", body: { useful } }),
  stats: (courseId) => request(`/courses/${courseId}/stats`),
};
