const API_BASE = "http://127.0.0.1:8000";

async function request(path, options) {
  const response = await fetch(API_BASE + path, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || "The backend request failed.");
  return data;
}

export const api = {
  baseUrl: API_BASE,
  health: () => request("/api/health"),
  uploadVideo: (file) => {
    const body = new FormData();
    body.append("file", file);
    return request("/api/analyze", { method: "POST", body });
  },
  getJob: (jobId) => request("/api/jobs/" + encodeURIComponent(jobId)),
};
