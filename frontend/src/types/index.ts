export interface User {
  id: string
  email: string
  name: string
  role: 'fan' | 'admin'
}

export interface MatchData {
  id: string
  title: string
  category: 'men' | 'women'
  venue?: string
  scheduled_time?: string | null
  team_a: string
  team_b: string
  team_a_short: string
  team_b_short: string
  status: string
  current_innings: number
  batting_team: string
  bowling_team: string
  runs: number
  wickets: number
  legal_balls: number
  overs: string
  overs_limit: number
  run_rate: number
  target: number | null
  required_run_rate: number | null
  first_innings_runs: number | null
  first_innings_wickets: number | null
  first_innings_balls: number | null
  result_summary: string | null
  source_type: string
  striker: string | null
  non_striker: string | null
  current_bowler: string | null
  recent_balls: string[]
  last_seq: number
  created_at: string
  updated_at: string
}

export interface BallEvent {
  seq: number
  match_id?: string
  matchId?: string
  innings: number
  over_number?: number
  over?: number
  ball_number?: number
  ball?: number
  batter: string
  bowler: string
  runs: number
  extras: number
  extra_type: string | null
  is_legal: boolean
  wicket: boolean
  wicket_type: string | null
  total_runs_ball: number
  commentary: string
  created_at: string
}

export interface BattingRow {
  player: string
  runs: number
  balls: number
  fours: number
  sixes: number
  strike_rate: number
  out: boolean
  dismissal: string
  wicket_type?: string | null
  bowler?: string | null
  fielder?: string | null
}

export interface BowlingRow {
  player: string
  overs: string
  maidens: number
  runs: number
  wickets: number
  economy: number
  wides: number
  noballs: number
  over_by_over?: { over: number; runs: number; wickets: number }[]
}

export interface OverSummary {
  over: number
  over_index: number
  runs: number
  wickets: number
  extras: number
  cumulative_score: string
  cumulative_runs: number
  run_rate: number
  balls: {
    seq: number
    label: string
    runs: number
    wicket: boolean
    commentary: string
    batter: string
    bowler: string
    ball_number: number
    is_legal: boolean
  }[]
}

export interface ScorecardData {
  match_id: string
  innings: number
  total_runs: number
  total_wickets: number
  overs: string
  extras: { wide: number; noball: number; bye: number; legbye: number; total: number }
  batting: BattingRow[]
  bowling: BowlingRow[]
  fall_of_wickets: { wicket: number; runs: number; over: string; player: string }[]
  over_summaries: OverSummary[]
}

export interface Prediction {
  id: string
  user_id: string
  match_id: string
  innings: number
  over_number: number
  bucket: '0-5' | '6-10' | '11+'
  actual_runs: number | null
  points: number | null
  result: string
  created_at: string
}

export interface LeaderboardEntry {
  rank: number
  user_id: string
  username: string
  total_points: number
  total_predictions: number
  correct_predictions: number
  accuracy: number
}

export interface ChatMsg {
  id: string
  user_id: string
  username: string
  role: string
  match_id: string
  text: string
  created_at: string
}
