import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { api, getWebSocketUrl } from "../services/api";
import type {
  Ball,
  ChatMessage,
  EngagementMetrics,
  LeaderboardEntry,
  MatchAnalytics,
  MatchSummary,
  WsConnectionState,
} from "../types/api";

const DEMO_MATCH_ID = "demo";

interface LiveMatchContextValue {
  matchId: string;
  match: MatchSummary | null;
  balls: Ball[];
  analytics: MatchAnalytics | null;
  leaderboard: LeaderboardEntry[];
  chatMessages: ChatMessage[];
  engagement: EngagementMetrics | null;
  lastSeq: number;
  wsState: WsConnectionState;
  loading: boolean;
  error: string | null;
  lastEventAt: string | null;
  replayedCount: number;
  refreshAll: () => Promise<void>;
  refreshLeaderboard: () => Promise<void>;
  refreshEngagement: () => Promise<void>;
  forceReconnect: () => void;
}

const LiveMatchContext = createContext<LiveMatchContextValue | null>(null);

export function LiveMatchProvider({ children }: { children: ReactNode }) {
  const [match, setMatch] = useState<MatchSummary | null>(null);
  const [balls, setBalls] = useState<Ball[]>([]);
  const [analytics, setAnalytics] = useState<MatchAnalytics | null>(null);
  const [leaderboard, setLeaderboard] = useState<LeaderboardEntry[]>([]);
  const [chatMessages, setChatMessages] = useState<ChatMessage[]>([]);
  const [engagement, setEngagement] = useState<EngagementMetrics | null>(null);
  const [wsState, setWsState] = useState<WsConnectionState>("connecting");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [lastEventAt, setLastEventAt] = useState<string | null>(null);
  const [replayedCount, setReplayedCount] = useState(0);
  const [connectNonce, setConnectNonce] = useState(0);

  const lastSeqRef = useRef<number>(0);
  const seenSeqRef = useRef<Set<number>>(new Set());
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimerRef = useRef<number | null>(null);
  const retryCountRef = useRef<number>(0);
  const refreshAnalyticsTimerRef = useRef<number | null>(null);

  const refreshLeaderboard = useCallback(async () => {
    try {
      const lb = await api.getLeaderboard(DEMO_MATCH_ID);
      setLeaderboard(lb.entries);
    } catch {
      // Keep previous leaderboard cleanly on transient failure
    }
  }, []);

  const refreshEngagement = useCallback(async () => {
    try {
      const eng = await api.getEngagement(DEMO_MATCH_ID);
      setEngagement(eng);
    } catch {
      // Non-fatal
    }
  }, []);

  const refreshMatchAndAnalytics = useCallback(async () => {
    try {
      const [m, an] = await Promise.all([
        api.getMatch(DEMO_MATCH_ID),
        api.getAnalytics(DEMO_MATCH_ID),
      ]);
      setMatch(m);
      setAnalytics(an);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load match state");
    }
  }, []);

  const scheduleDerivedRefresh = useCallback(() => {
    if (refreshAnalyticsTimerRef.current !== null) return;
    refreshAnalyticsTimerRef.current = window.setTimeout(() => {
      refreshAnalyticsTimerRef.current = null;
      void refreshMatchAndAnalytics();
      void refreshEngagement();
    }, 350);
  }, [refreshEngagement, refreshMatchAndAnalytics]);

  const refreshAll = useCallback(async () => {
    try {
      const [m, bResp, an, lb, chat, eng] = await Promise.all([
        api.getMatch(DEMO_MATCH_ID),
        api.getBalls(DEMO_MATCH_ID, 0),
        api.getAnalytics(DEMO_MATCH_ID),
        api.getLeaderboard(DEMO_MATCH_ID),
        api.getChat(DEMO_MATCH_ID, 80),
        api.getEngagement(DEMO_MATCH_ID),
      ]);
      setMatch(m);
      setBalls(bResp.balls);
      seenSeqRef.current = new Set(bResp.balls.map((b) => b.seq));
      lastSeqRef.current = bResp.balls.reduce((acc, b) => Math.max(acc, b.seq), 0);
      setAnalytics(an);
      setLeaderboard(lb.entries);
      setChatMessages(chat);
      setEngagement(eng);
      setError(null);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to connect to Krikbuzz Live backend."
      );
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshAll();
  }, [refreshAll]);

  useEffect(() => {
    let active = true;

    const connect = () => {
      if (!active) return;
      const since = lastSeqRef.current;
      setWsState(retryCountRef.current > 0 ? "reconnecting" : "connecting");

      const ws = new WebSocket(getWebSocketUrl(DEMO_MATCH_ID, since));
      wsRef.current = ws;

      ws.onopen = () => {
        if (!active) return;
        retryCountRef.current = 0;
        setWsState("live");
      };

      ws.onmessage = (evt) => {
        if (!active) return;
        try {
          const data = JSON.parse(evt.data as string) as Record<string, unknown>;
          const type = data.type as string | undefined;

          if (type === "ping") return;

          if (type === "ball") {
            const ball = data as unknown as Ball;
            if (seenSeqRef.current.has(ball.seq)) {
              return; // Deduplicate strictly by sequence number
            }
            const isReplay = ball.seq <= lastSeqRef.current;
            seenSeqRef.current.add(ball.seq);
            if (ball.seq > lastSeqRef.current) {
              lastSeqRef.current = ball.seq;
            }
            if (!isReplay && since > 0 && ball.seq > since) {
              setReplayedCount((c) => c + 1);
            }
            setBalls((prev) => [...prev, ball].sort((a, b) => a.seq - b.seq));
            setLastEventAt(new Date().toLocaleTimeString());
            scheduleDerivedRefresh();
            return;
          }

          if (type === "commentary") {
            const seq = Number(data.seq);
            const commentary = String(data.commentary ?? "");
            const commentary_source = String(data.commentary_source ?? "gemini");
            setBalls((prev) =>
              prev.map((b) =>
                b.seq === seq ? { ...b, commentary, commentary_source } : b
              )
            );
            return;
          }

          if (type === "chat") {
            const msg = data as unknown as ChatMessage;
            setChatMessages((prev) =>
              prev.some((m) => m.id === msg.id) ? prev : [...prev, msg]
            );
            void refreshEngagement();
            return;
          }

          if (type === "leaderboard") {
            const entries = (data.entries as LeaderboardEntry[]) ?? [];
            setLeaderboard(entries);
            return;
          }

          if (type === "match_reset") {
            seenSeqRef.current.clear();
            lastSeqRef.current = 0;
            setBalls([]);
            void refreshAll();
          }
        } catch {
          // Ignore malformed payloads
        }
      };

      ws.onerror = () => {
        if (!active) return;
        setWsState("reconnecting");
      };

      ws.onclose = () => {
        if (!active) return;
        retryCountRef.current += 1;
        setWsState(retryCountRef.current > 5 ? "offline" : "reconnecting");
        const delayMs = Math.min(8000, 1000 * Math.pow(1.5, Math.min(retryCountRef.current, 5)));
        reconnectTimerRef.current = window.setTimeout(connect, delayMs);
      };
    };

    connect();

    return () => {
      active = false;
      if (reconnectTimerRef.current !== null) {
        window.clearTimeout(reconnectTimerRef.current);
      }
      if (refreshAnalyticsTimerRef.current !== null) {
        window.clearTimeout(refreshAnalyticsTimerRef.current);
      }
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
    };
  }, [connectNonce, refreshAll, refreshEngagement, scheduleDerivedRefresh]);

  const forceReconnect = useCallback(() => {
    if (wsRef.current) {
      wsRef.current.close();
    }
    retryCountRef.current = 0;
    setConnectNonce((n) => n + 1);
  }, []);

  const value = useMemo(
    () => ({
      matchId: DEMO_MATCH_ID,
      match,
      balls,
      analytics,
      leaderboard,
      chatMessages,
      engagement,
      lastSeq: lastSeqRef.current,
      wsState,
      loading,
      error,
      lastEventAt,
      replayedCount,
      refreshAll,
      refreshLeaderboard,
      refreshEngagement,
      forceReconnect,
    }),
    [
      match,
      balls,
      analytics,
      leaderboard,
      chatMessages,
      engagement,
      wsState,
      loading,
      error,
      lastEventAt,
      replayedCount,
      refreshAll,
      refreshLeaderboard,
      refreshEngagement,
      forceReconnect,
    ]
  );

  return <LiveMatchContext.Provider value={value}>{children}</LiveMatchContext.Provider>;
}

export function useLiveMatch(): LiveMatchContextValue {
  const ctx = useContext(LiveMatchContext);
  if (!ctx) {
    throw new Error("useLiveMatch must be used inside LiveMatchProvider");
  }
  return ctx;
}
