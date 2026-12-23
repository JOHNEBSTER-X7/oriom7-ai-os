/** ORIOM7 TypeScript SDK. Node.js 18+ and modern browsers. */
export type Oriom7ClientOptions = { apiKey: string; baseUrl?: string };
export type PromptSearchOptions = {
  category?: string; tag?: string; prompt_type?: string; source?: string; limit?: number; offset?: number;
};
export type PromptSearchResponse = {
  items: Array<{ record_id: string; title: string; description?: string; source_key: string;
    source_url?: string; licence_id?: string; review_status: string; content_hash: string }>;
  count: number; limit: number; offset: number; status_filter: string; content_included: false;
};
export class Oriom7ApiError extends Error {
  constructor(message: string, public readonly status: number, public readonly response: unknown) {
    super(message); this.name = "Oriom7ApiError";
  }
}
export class Oriom7Client {
  private readonly apiKey: string;
  private readonly baseUrl: string;
  constructor(options: Oriom7ClientOptions) {
    if (!options.apiKey) throw new Error("apiKey is required");
    this.apiKey = options.apiKey;
    this.baseUrl = (options.baseUrl ?? "https://api.oriom7.com").replace(/\/$/, "");
  }
  async request<T>(path: string, init: RequestInit = {}): Promise<T> {
    if (!path.startsWith("/") || path.startsWith("//")) throw new Error("path must be an absolute API path");
    const response = await fetch(this.baseUrl + path, { ...init, headers: {
      Accept: "application/json", Authorization: `Bearer ${this.apiKey}`,
      ...(init.body ? { "Content-Type": "application/json" } : {}), ...init.headers,
    } });
    const payload: unknown = await response.json().catch(() => ({}));
    if (!response.ok) {
      const detail = (payload as {detail?:{code?:string;message?:string}})?.detail;
      throw new Oriom7ApiError(detail?.message || detail?.code || `ORIOM7 API request failed (${response.status})`, response.status, payload);
    }
    return payload as T;
  }
  searchPrompts(query: string, options: PromptSearchOptions = {}) {
    const params = new URLSearchParams({ q: query });
    for (const [key, value] of Object.entries(options)) if (value !== undefined) params.set(key, String(value));
    return this.request<PromptSearchResponse>(`/v1/prompt-catalogue/search?${params}`);
  }
  getPrompt(recordId: string) {
    return this.request<{item: PromptSearchResponse["items"][number] & {content: string}; execution_allowed: false}>(
      `/v1/prompt-catalogue/${encodeURIComponent(recordId)}`);
  }
}
