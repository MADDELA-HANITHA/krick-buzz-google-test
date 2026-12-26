import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Activity, Bot, MessageSquare, Radio, ShieldCheck, Trophy, Zap } from 'lucide-react'
import { api } from '../services/api'
import type { MatchData } from '../types'

export function LandingPage() {
  const [match, setMatch] = useState<MatchData | null>(null)

  useEffect(() => {
    api
      .get<MatchData>('/api/matches/demo')
      .then((res) => setMatch(res.data))
      .catch(() => {})
  }, [])

  return (
    <div className="mx-auto max-w-7xl px-4 py-12 sm:px-6 lg:py-20">
      <div className="grid items-center gap-12 lg:grid-cols-2">
        <div>
          <div className="inline-flex items-center gap-2 rounded-full border border-pitch-500/30 bg-pitch-500/10 px-3.5 py-1 text-xs font-semibold text-pitch-400">
            <span className="h-2 w-2 rounded-full bg-pitch-400 live-dot" />
            DEMO SIMULATION • ALWAYS LIVE
          </div>
          <h1 className="mt-6 text-4xl font-black tracking-tight text-white sm:text-6xl">
            Krikbuzz <span className="text-pitch-400">Live</span>
          </h1>
          <p className="mt-3 text-lg font-medium text-pitch-300/90">
            Every Ball. Every Fan. Every Moment. Powered by AI.
          </p>
          <p className="mt-4 max-w-xl text-sm leading-relaxed text-slate-300 sm:text-base">
            Experience an AI-powered real-time cricket match centre driven by our own continuous backend simulator.
            Watch ball-by-ball updates over WebSocket, predict over runs, compete on the live leaderboard, chat with
            fans, and ask the AI match assistant grounded strictly in database records.
          </p>

          <div className="mt-8 flex flex-wrap gap-3">
            <Link
              to="/dashboard"
              className="inline-flex items-center gap-2 rounded-xl bg-pitch-500 px-6 py-3 text-sm font-bold text-navy-950 shadow-lg shadow-pitch-500/20 transition hover:bg-pitch-400"
            >
              <Radio className="h-4 w-4" />
              Watch Live Demo
            </Link>
            <Link
              to="/signup"
              className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/5 px-6 py-3 text-sm font-semibold text-white transition hover:bg-white/10"
            >
              Get Started
            </Link>
          </div>
        </div>

        <div className="card-surface p-6">
          <div className="flex items-center justify-between border-b border-white/10 pb-4">
            <div className="flex items-center gap-2">
              <span className="h-2.5 w-2.5 rounded-full bg-pitch-400 live-dot" />
              <span className="text-xs font-bold uppercase tracking-wider text-pitch-400">Live Demo Match</span>
            </div>
            <span className="rounded-md bg-amber-500/15 px-2 py-0.5 text-[10px] font-bold text-amber-300">
              DEMO SIMULATION
            </span>
          </div>

          {match ? (
            <div className="mt-6">
              <p className="text-xs text-slate-400">{match.title}</p>
              <div className="mt-3 flex items-end justify-between">
                <div>
                  <p className="text-sm font-semibold text-slate-300">{match.batting_team}</p>
                  <p className="text-5xl font-black tracking-tight text-white">
                    {match.runs}/{match.wickets}
                  </p>
                </div>
                <div className="text-right">
                  <p className="text-sm font-semibold text-pitch-400">Overs {match.overs}</p>
                  <p className="text-xs text-slate-400">CRR: {match.run_rate.toFixed(2)}</p>
                  {match.target && (
                    <p className="text-xs text-amber-300">Target: {match.target}</p>
                  )}
                </div>
              </div>
              <div className="mt-5 flex items-center gap-2">
                {match.recent_balls.slice(-6).map((b, i) => (
                  <span
                    key={i}
                    className={`flex h-9 w-9 items-center justify-center rounded-full text-xs font-bold ${
                      b === 'W'
                        ? 'bg-red-500/20 text-red-400 ring-1 ring-red-500/40'
                        : b === '6'
                        ? 'bg-pitch-500/20 text-pitch-300 ring-1 ring-pitch-500/40'
                        : b === '4'
                        ? 'bg-sky-500/20 text-sky-300 ring-1 ring-sky-500/40'
                        : 'bg-white/10 text-slate-200'
                    }`}
                  >
                    {b}
                  </span>
                ))}
              </div>
            </div>
          ) : (
            <div className="mt-8 text-sm text-slate-400">Connecting to live match simulator...</div>
          )}
        </div>
      </div>

      <div className="mt-16 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {[
          { icon: Zap, title: 'Real-Time WebSockets', desc: 'Sequence-based broadcasting with missed-ball replay and automatic reconnection.' },
          { icon: Bot, title: 'AI Match Assistant', desc: 'Ask questions about the match and get answers strictly grounded in stored ball records.' },
          { icon: Trophy, title: 'Over Predictions', desc: 'Predict upcoming over runs (0-5, 6-10, 11+) and climb the live fan leaderboard.' },
          { icon: MessageSquare, title: 'Moderated Fan Chat', desc: 'Real-time fan chat with rate limiting (5/10s) and deterministic/AI moderation.' },
          { icon: Activity, title: 'Full Scorecards', desc: 'Batting, bowling, fall of wickets, and over-by-over graphs computed from DB records.' },
          { icon: ShieldCheck, title: 'Admin Simulator Controls', desc: 'Protected admin dashboard to start, pause, resume, trigger balls, or reset matches.' },
        ].map(({ icon: Icon, title, desc }) => (
          <div key={title} className="card-surface p-5">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-pitch-500/15 text-pitch-400">
              <Icon className="h-5 w-5" />
            </div>
            <h3 className="mt-4 text-base font-bold text-white">{title}</h3>
            <p className="mt-1.5 text-sm text-slate-400">{desc}</p>
          </div>
        ))}
      </div>

      <footer className="mt-20 border-t border-white/10 pt-6 text-center text-xs text-slate-500">
        Krikbuzz Live — All match data is generated by an internal backend simulator and clearly labelled as DEMO SIMULATION.
      </footer>
    </div>
  )
}
