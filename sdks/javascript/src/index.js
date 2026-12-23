/** Minimal ORIOM7 Developer API client. Node.js 18+; no third-party dependencies. */
export class Oriom7Client {
  constructor({ apiKey, baseUrl = "https://api.oriom7.com" }) {
    if (!apiKey) throw new Error("apiKey is required");
    this.apiKey = apiKey;
    this.baseUrl = baseUrl.replace(/\/$/, "");
  }
  async request(path, { method = "GET", body } = {}) {
    const response = await fetch(this.baseUrl + path, {
      method,
      headers: { Authorization: `Bearer ${this.apiKey}`, Accept: "application/json",
        ...(body === undefined ? {} : { "Content-Type": "application/json" }) },
      ...(body === undefined ? {} : { body: JSON.stringify(body) }),
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      const error = new Error(data?.detail?.code || `ORIOM7 API error (${response.status})`);
      error.status = response.status; error.response = data; throw error;
    }
    return data;
  }
  searchPrompts(query, options = {}) {
    const params = new URLSearchParams({ q: query, ...options });
    return this.request(`/v1/prompt-catalogue/search?${params}`);
  }
  getPrompt(recordId) {
    return this.request(`/v1/prompt-catalogue/${encodeURIComponent(recordId)}`);
  }
}
