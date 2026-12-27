import type {
  AskResponse,
  AuthResponse,
  BallsResponse,
  ChatMessage,
  EngagementMetrics,
  HealthResponse,
  InningsSummary,
  LeaderboardResponse,
  MatchAnalytics,
  MatchSummary,
  PredictionBucket,
  PredictionRecord,
  UserProfile,
} from "../types/api";

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? "").replace(/\/$/, "");

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export function getWebSocketUrl(matchId: string, since: number): string {
  const configured = (import.meta.env.VITE_WS_BASE_URL ?? "").replace(/\/$/, "");
  if (configured) {
    return `${configured}/ws?matchId=${encodeURIComponent(matchId)}&since=${since}`;
  }
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  return `${protocol}//${window.location.host}/ws?matchId=${encodeURIComponent(matchId)}&since=${since}`;
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null
): Promise<T> {
  const headers: Record<string, string> = {
    Accept: "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };

  if (options.body && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    let message = `Request failed (HTTP ${response.status})`;
    try {
      const payload = (await response.json()) as { detail?: string };
      if (payload.detail) {
        message = payload.detail;
      }
    } catch {
      // Keep default HTTP message
    }
    throw new ApiError(message, response.status);
  }

  return (await response.json()) as T;
}

export const api = {
  health: (signal?: AbortSignal) => request<HealthResponse>("/api/health", { signal }),

  signup: (payload: { name: string; email: string; password: string }) =>
    request<AuthResponse>("/api/auth/signup", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  login: (payload: { email: string; password: string }) =>
    request<AuthResponse>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  me: (token: string) => request<UserProfile>("/api/auth/me", {}, token),

  listMatches: () => request<MatchSummary[]>("/api/matches"),

  getMatch: (matchId: string) => request<MatchSummary>(`/api/matches/${encodeURIComponent(matchId)}`),

  getBalls: (matchId: string, since = 0) =>
    request<BallsResponse>(`/api/matches/${encodeURIComponent(matchId)}/balls?since=${since}`),

  getAnalytics: (matchId: string, innings?: number) => {
    const query = innings ? `?innings=${innings}` : "";
    return request<MatchAnalytics>(`/api/matches/${encodeURIComponent(matchId)}/analytics${query}`);
  },

  submitPrediction: (
    matchId: string,
    payload: { innings: number; over: number; bucket: PredictionBucket },
    token: string
  ) =>
    request<PredictionRecord>(
      `/api/matches/${encodeURIComponent(matchId)}/predictions`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
      token
    ),

  getMyPredictions: (matchId: string, token: string) =>
    request<PredictionRecord[]>(
      `/api/matches/${encodeURIComponent(matchId)}/predictions/me`,
      {},
      token
    ),

  getLeaderboard: (matchId: string) =>
    request<LeaderboardResponse>(`/api/matches/${encodeURIComponent(matchId)}/leaderboard`),

  getChat: (matchId: string, limit = 60) =>
    request<ChatMessage[]>(`/api/matches/${encodeURIComponent(matchId)}/chat?limit=${limit}`),

  postChat: (matchId: string, text: string, token: string) =>
    request<ChatMessage>(
      `/api/matches/${encodeURIComponent(matchId)}/chat`,
      {
        method: "POST",
        body: JSON.stringify({ text }),
      },
      token
    ),

  askMatch: (matchId: string, question: string) =>
    request<AskResponse>(`/api/matches/${encodeURIComponent(matchId)}/ask`, {
      method: "POST",
      body: JSON.stringify({ question }),
    }),

  getSummary: (matchId: string, innings?: number) => {
    const query = innings ? `?innings=${innings}` : "";
    return request<InningsSummary>(`/api/matches/${encodeURIComponent(matchId)}/summary${query}`);
  },

  getEngagement: (matchId: string) =>
    request<EngagementMetrics>(`/api/matches/${encodeURIComponent(matchId)}/engagement`),

  simulate: (matchId: string, payload: { count?: number; reset?: boolean }, token: string) =>
    request<{ match_id: string; generated_count: number; latest_seq: number }>(
      `/api/matches/${encodeURIComponent(matchId)}/simulate`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      },
      token
    ),
};
