export type UserRole = "fan" | "admin";

export interface HealthResponse {
  status: "ok";
}

export interface UserPublic {
  id: string;
  email: string;
  name: string;
  role: UserRole;
}

export interface UserProfile extends UserPublic {
  created_at: string;
}

export interface AuthResponse {
  token: string;
  user: UserPublic;
}

export interface Ball {
  id: number;
  match_id: string;
  innings: number;
  seq: number;
  over_number: number;
  ball_number: number;
  batter: string;
  bowler: string;
  runs_batter: number;
  extras: number;
  extra_type: string | null;
  total_runs: number;
  wicket: boolean;
  wicket_type: string | null;
  dismissed_batter: string | null;
  delivery_type: string;
  is_legal: boolean;
  commentary: string | null;
  commentary_source: string | null;
  created_at: string;
}

export interface BallsResponse {
  balls: Ball[];
}

export interface InningsScorecard {
  innings: number;
  batting_team: string;
  bowling_team: string;
  runs: number;
  wickets: number;
  legal_balls: number;
  overs: string;
  run_rate: number;
  extras: number;
  wides: number;
  no_balls: number;
  byes: number;
  leg_byes: number;
  fours: number;
  sixes: number;
  dots: number;
  completed_overs: number;
  next_predictable_over: number;
  current_batter: string | null;
  current_bowler: string | null;
  last_seq: number;
}

export interface MatchSummary {
  id: string;
  name: string;
  team_home: string;
  team_home_code: string;
  team_away: string;
  team_away_code: string;
  venue: string;
  format_overs: number;
  is_demo: boolean;
  status: string;
  current_innings: number;
  batting_team: string;
  bowling_team: string;
  target_score: number | null;
  result_text: string | null;
  created_at: string;
  scoreboard: InningsScorecard;
  innings_scores: InningsScorecard[];
  recent_balls: Ball[];
}

export interface RunsPerOverPoint {
  over: number;
  runs: number;
  wickets: number;
  fours: number;
  sixes: number;
  extras: number;
  cumulative_runs: number;
  run_rate: number;
  momentum_index: number;
  momentum_delta: number;
  legal_balls: number;
}

export interface WicketEvent {
  wicket_number: number;
  seq: number;
  over: string;
  over_number: number;
  batter: string;
  bowler: string;
  wicket_type: string;
  team_score: number;
}

export interface Partnership {
  wicket_number: number;
  label: string;
  runs: number;
  balls: number;
  batters: string[];
}

export interface BatterStat {
  batter: string;
  runs: number;
  balls: number;
  fours: number;
  sixes: number;
  out: boolean;
  dismissal: string | null;
  strike_rate: number;
}

export interface BowlerStat {
  bowler: string;
  legal_balls: number;
  overs: string;
  runs_conceded: number;
  wickets: number;
  wides: number;
  no_balls: number;
  economy: number;
}

export interface MatchAnalytics {
  match_id: string;
  innings: number;
  scoreboard: InningsScorecard;
  runs_per_over: RunsPerOverPoint[];
  wicket_timeline: WicketEvent[];
  partnerships: Partnership[];
  scoring_distribution: {
    dots: number;
    singles: number;
    doubles: number;
    triples: number;
    fours: number;
    sixes: number;
    wickets: number;
    extras: number;
  };
  boundary_runs: number;
  boundary_percentage: number;
  batting: BatterStat[];
  bowling: BowlerStat[];
}

export type PredictionBucket = "0-5" | "6-10" | "11+";

export interface PredictionRecord {
  id: string;
  user_id: string;
  match_id: string;
  innings: number;
  over: number;
  bucket: PredictionBucket;
  points: number | null;
  actual_runs: number | null;
  actual_bucket: string | null;
  settled: boolean;
  created_at: string;
}

export interface LeaderboardEntry {
  rank: number;
  user_id: string;
  name: string;
  points: number;
  total_predictions: number;
  settled_predictions: number;
  exact_hits: number;
  adjacent_hits: number;
  badge: string;
}

export interface LeaderboardResponse {
  match_id: string;
  entries: LeaderboardEntry[];
}

export interface ChatMessage {
  id: string;
  match_id: string;
  user_id: string;
  user_name: string;
  text: string;
  moderation_status: string;
  created_at: string;
}

export interface AskResponse {
  answer: string;
  source: string | null;
  grounded: boolean;
}

export interface InningsSummary {
  match_id: string;
  innings: number;
  through_seq: number;
  highlights: string[];
  scoring_pattern: string;
  wicket_summary: string;
  momentum_summary: string;
  source: string;
  ai_generated: boolean;
  created_at: string;
}

export interface EngagementMetrics {
  match_id: string;
  total_chat_messages: number;
  active_chat_users: number;
  total_predictions: number;
  unique_predictors: number;
  registered_fans: number;
  participation_rate_pct: number;
  prediction_distribution: Record<string, number>;
  recent_chat_per_minute: number;
}

export type ServiceCheckState = "checking" | "online" | "error";
export type WsConnectionState = "connecting" | "live" | "reconnecting" | "offline";
