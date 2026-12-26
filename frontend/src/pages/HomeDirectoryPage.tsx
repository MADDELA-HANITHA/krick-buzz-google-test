import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { RefreshCw, Search, Trophy } from 'lucide-react'
import { api } from '../services/api'
import type { MatchData } from '../types'

const TEAM_FLAGS: Record<string, string> = {
  IND: '🇮🇳',
  'IND-W': '🇮🇳',
  AUS: '🇦🇺',
  'AUS-W': '🇦🇺',
  MI: '🔵',
  CSK: '🟡',
  ENG: '🏴',
  SA: '🇿🇦',
  NZ: '🇳🇿',
  SL: '🇱🇰',
}

function teamFlag(short: string) {
  return TEAM_FLAGS[short] || '🏏'
}

type StatusTab = 'all' | 'live' | 'upcoming' | 'completed'
type FormatPill = 'all' | 't20' | 'odi' | 'test' | 'ipl'

export function HomeDirectoryPage({ initialStatus = 'all' }: { initialStatus?: StatusTab }) {
  const [searchParams] = useSearchParams()
  const [category, setCategory] = useState<'men' | 'women'>('men')
  const [statusTab, setStatusTab] = useState<StatusTab>(initialStatus)
  const [formatPill, setFormatPill] = useState<FormatPill>('all')
  const [query, setQuery] = useState(() => searchParams.get('q') || '')
  const [matches, setMatches] = useState<MatchData[]>([])
  const [loading, setLoading] = useState(true)
  const [lastUpdated, setLastUpdated] = useState<string>('')

  useEffect(() => {
    setStatusTab(initialStatus)
  }, [initialStatus])

  useEffect(() => {
    const q = searchParams.get('q')
    if (q !== null) setQuery(q)
  }, [searchParams])

  const loadMatches = useCallback(async () => {
    setLoading(true)
    try {
      const res = await api.get<MatchData[]>('/api/matches')
      setMatches(res.data)
      setLastUpdated(new Date().toLocaleTimeString())
    } catch {
      // handled gracefully
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    loadMatches()
  }, [loadMatches])

  const categoryMatches = useMemo(
    () => matches.filter((m) => (m.category || 'men') === category),
    [matches, category]
  )

  const counts = useMemo(() => {
    return {
      all: categoryMatches.length,
      live: categoryMatches.filter((m) => m.status === 'live').length,
      upcoming: categoryMatches.filter((m) => m.status === 'upcoming').length,
      completed: categoryMatches.filter((m) => m.status === 'completed').length,
    }
  }, [categoryMatches])

  const liveMatches = useMemo(
    () => categoryMatches.filter((m) => m.status === 'live'),
    [categoryMatches]
  )

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    // When searching, search across ALL matches (Men's + Women's + all statuses)
    const pool = q ? matches : categoryMatches
    return pool.filter((m) => {
      if (!q && statusTab !== 'all' && m.status !== statusTab) return false
      if (!q && formatPill === 'ipl' && !m.title.toLowerCase().includes('ipl')) return false
      if (!q && formatPill === 'odi' && !m.title.toLowerCase().includes('odi')) return false
      if (!q && formatPill === 'test' && !m.title.toLowerCase().includes('test')) return false
      if (!q && formatPill === 't20' && (!m.title.toLowerCase().includes('t20') || m.title.toLowerCase().includes('ipl'))) return false
      if (
        q &&
        !m.title.toLowerCase().includes(q) &&
        !m.team_a.toLowerCase().includes(q) &&
        !m.team_b.toLowerCase().includes(q) &&
        !(m.venue || '').toLowerCase().includes(q)
      ) {
        return false
      }
      return true
    })
  }, [matches, categoryMatches, statusTab, formatPill, query])

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
      {/* Header Row */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-black tracking-tight text-white">Match Centre</h1>
          <p className="text-xs text-slate-400">
            {lastUpdated ? `Last updated: ${lastUpdated}` : 'Syncing matches...'}
          </p>
        </div>
        <button
          onClick={loadMatches}
          className="inline-flex items-center gap-1.5 rounded-xl bg-[#009270] px-4 py-2 text-xs font-bold text-white transition hover:bg-[#00a881]"
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? 'animate-spin' : ''}`} />
          Sync Scores
        </button>
      </div>

      {/* Men's / Women's Separate Toggle */}
      <div className="mt-5 flex gap-2">
        <button
          onClick={() => setCategory('men')}
          className={`rounded-xl px-5 py-2 text-sm font-bold transition ${
            category === 'men'
              ? 'bg-[#009270] text-white'
              : 'border border-white/10 bg-navy-900 text-slate-300 hover:text-white'
          }`}
        >
          Men&apos;s Cricket
        </button>
        <button
          onClick={() => setCategory('women')}
          className={`rounded-xl px-5 py-2 text-sm font-bold transition ${
            category === 'women'
              ? 'bg-[#009270] text-white'
              : 'border border-white/10 bg-navy-900 text-slate-300 hover:text-white'
          }`}
        >
          Women&apos;s Cricket
        </button>
      </div>

      {/* Featured Live Match Horizontal Ticker */}
      {liveMatches.length > 0 && (
        <div className="mt-5">
          <p className="mb-2 text-[11px] font-bold uppercase tracking-wider text-pitch-400">
            Live Now
          </p>
          <div className="flex gap-3 overflow-x-auto pb-2">
            {liveMatches.map((m) => (
              <Link
                key={m.id}
                to={`/match/${m.id}`}
                className="card-surface min-w-[280px] shrink-0 p-4 transition hover:border-pitch-500/60"
              >
                <div className="flex items-center justify-between">
                  <span className="inline-flex items-center gap-1.5 rounded bg-red-500/15 px-2 py-0.5 text-[10px] font-bold text-red-400">
                    <span className="h-1.5 w-1.5 rounded-full bg-red-400 live-dot" />
                    LIVE
                  </span>
                  <span className="text-[10px] font-semibold text-amber-300">{m.source_type}</span>
                </div>
                <p className="mt-2 truncate text-xs font-bold text-slate-300">{m.title}</p>
                <div className="mt-3 flex items-end justify-between">
                  <div>
                    <p className="text-sm font-bold text-white">
                      {teamFlag(m.team_a_short)} {m.batting_team}
                    </p>
                    <p className="text-2xl font-black text-white">
                      {m.runs}/{m.wickets}{' '}
                      <span className="text-xs font-semibold text-pitch-400">({m.overs})</span>
                    </p>
                  </div>
                  <span className="text-[11px] font-semibold text-sky-400">CRR {m.run_rate.toFixed(2)}</span>
                </div>
              </Link>
            ))}
          </div>
        </div>
      )}

      {/* Top Filter Bar */}
      <div className="card-surface mt-6 p-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-1.5">
            {(
              [
                ['all', `All (${counts.all})`],
                ['live', `Live (${counts.live})`],
                ['upcoming', `Upcoming (${counts.upcoming})`],
                ['completed', `Completed (${counts.completed})`],
              ] as const
            ).map(([id, label]) => (
              <button
                key={id}
                onClick={() => setStatusTab(id)}
                className={`rounded-lg px-3.5 py-1.5 text-xs font-bold transition ${
                  statusTab === id
                    ? 'bg-[#009270] text-white'
                    : 'bg-navy-950/70 text-slate-300 hover:text-white'
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          {query.trim() && (
            <button
              onClick={() => setQuery('')}
              className="text-xs font-semibold text-pitch-400 hover:underline"
            >
              Showing results for &quot;{query}&quot; • Clear ×
            </button>
          )}
        </div>

        <div className="mt-3 flex flex-wrap gap-1.5 border-t border-white/10 pt-3">
          {(
            [
              ['all', 'All Formats'],
              ['t20', 'T20'],
              ['odi', 'ODI'],
              ['test', 'Test'],
              ['ipl', 'IPL'],
            ] as const
          ).map(([id, label]) => (
            <button
              key={id}
              onClick={() => setFormatPill(id)}
              className={`rounded-full px-3 py-1 text-[11px] font-semibold transition ${
                formatPill === id
                  ? 'bg-sky-500/20 text-sky-300 ring-1 ring-sky-500/40'
                  : 'border border-white/10 text-slate-300 hover:text-white'
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Rich Match Cards Grid */}
      <div className="mt-6 grid gap-4 md:grid-cols-2 lg:grid-cols-3">
        {filtered.map((m) => (
          <Link
            key={m.id}
            to={`/match/${m.id}`}
            className="card-surface flex flex-col justify-between p-4 transition hover:border-pitch-500/50"
          >
            <div>
              <div className="flex items-center justify-between gap-2">
                <span
                  className={`rounded px-2 py-0.5 text-[10px] font-bold uppercase ${
                    m.status === 'live'
                      ? 'bg-red-500/15 text-red-400'
                      : m.status === 'upcoming'
                      ? 'bg-sky-500/15 text-sky-300'
                      : 'bg-white/10 text-slate-300'
                  }`}
                >
                  {m.status === 'live' ? '● LIVE' : m.status === 'upcoming' ? 'UPCOMING' : 'RESULT'}
                </span>
                <span className="text-[10px] font-semibold text-slate-400">
                  {m.scheduled_time || m.venue}
                </span>
              </div>

              <p className="mt-2 text-xs font-semibold text-slate-300">{m.title}</p>

              <div className="mt-3 space-y-2">
                <div className="flex items-center justify-between text-sm">
                  <span className="font-bold text-white">
                    {teamFlag(m.team_a_short)} {m.team_a}
                  </span>
                  {m.status !== 'upcoming' && (
                    <span className="font-black text-white">
                      {m.batting_team === m.team_a ? `${m.runs}/${m.wickets} (${m.overs})` : m.first_innings_runs !== null ? `${m.first_innings_runs}/${m.first_innings_wickets}` : ''}
                    </span>
                  )}
                </div>
                <div className="flex items-center justify-between text-sm">
                  <span className="font-bold text-white">
                    {teamFlag(m.team_b_short)} {m.team_b}
                  </span>
                  {m.status !== 'upcoming' && (
                    <span className="font-black text-white">
                      {m.batting_team === m.team_b ? `${m.runs}/${m.wickets} (${m.overs})` : ''}
                    </span>
                  )}
                </div>
              </div>
            </div>

            <div className="mt-4 flex items-center justify-between border-t border-white/10 pt-2.5 text-[11px]">
              <span className="truncate text-pitch-400">
                {m.result_summary ||
                  (m.status === 'upcoming'
                    ? `${m.scheduled_time || 'Scheduled'} • ${m.venue}`
                    : `CRR ${m.run_rate.toFixed(2)} • ${m.venue}`)}
              </span>
              <span className="shrink-0 font-bold text-sky-400">Open →</span>
            </div>
          </Link>
        ))}

        {!loading && filtered.length === 0 && (
          <div className="card-surface col-span-full p-8 text-center text-sm text-slate-400">
            No matches found for this filter. Try switching format or clearing the search.
          </div>
        )}
      </div>

      {/* Quick Leaderboard Banner */}
      <div className="card-surface mt-8 flex flex-wrap items-center justify-between gap-4 p-5">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-amber-500/20 text-amber-400">
            <Trophy className="h-5 w-5" />
          </div>
          <div>
            <h2 className="text-sm font-bold text-white">Fan Prediction Leaderboard</h2>
            <p className="text-xs text-slate-400">Predict upcoming overs and compete with other fans live.</p>
          </div>
        </div>
        <Link
          to="/leaderboard"
          className="rounded-xl bg-amber-500 px-4 py-2 text-xs font-bold text-navy-950 transition hover:bg-amber-400"
        >
          View Leaderboard
        </Link>
      </div>
    </div>
  )
}
