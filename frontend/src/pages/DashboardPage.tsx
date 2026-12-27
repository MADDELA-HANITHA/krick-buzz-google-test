import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useLocation, useNavigate, useParams, useSearchParams } from 'react-router-dom'
import {
  Activity,
  BarChart3,
  Bot,
  ChevronLeft,
  ChevronRight,
  ExternalLink,
  FileText,
  Flame,
  Info,
  MessageSquare,
  Newspaper,
  Play,
  Radio,
  Search,
  Send,
  Sparkles,
  Trophy,
  Users,
} from 'lucide-react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { api, getWsUrl } from '../services/api'
import { useAuth } from '../context/AuthContext'
import { EmojiPicker } from '../components/EmojiPicker'
import type {
  BallEvent,
  ChatMsg,
  LeaderboardEntry,
  MatchData,
  Prediction,
  ScorecardData,
} from '../types'

type MatchTab =
  | 'info'
  | 'live'
  | 'scorecard'
  | 'squads'
  | 'overs'
  | 'graphs'
  | 'highlights'
  | 'commentary'
  | 'news'
  | 'predictions'
  | 'leaderboard'

type FormatFilter = 'all' | 't20' | 'odi' | 'test' | 'ipl'

const TEAM_PLAYING_XI: Record<string, string[]> = {
  India: [
    'Rohit Sharma (C)', 'Shubman Gill', 'Virat Kohli', 'Abhishek Sharma',
    'Suryakumar Yadav', 'KL Rahul', 'Rishabh Pant (WK)', 'Hardik Pandya',
    'Ravindra Jadeja', 'Jasprit Bumrah', 'Mohammed Siraj',
  ],
  Australia: [
    'Travis Head', 'Mitchell Marsh (C)', 'Steve Smith', 'Marnus Labuschagne',
    'Glenn Maxwell', 'Alex Carey (WK)', 'Marcus Stoinis', 'Pat Cummins',
    'Mitchell Starc', 'Adam Zampa', 'Josh Hazlewood',
  ],
  'India Women': [
    'Smriti Mandhana', 'Shafali Verma', 'Jemimah Rodrigues', 'Harmanpreet Kaur (C)',
    'Richa Ghosh (WK)', 'Deepti Sharma', 'Pooja Vastrakar', 'Radha Yadav',
    'Sneh Rana', 'Renuka Singh', 'Shreyanka Patil',
  ],
  'Australia Women': [
    'Alyssa Healy (C/WK)', 'Beth Mooney', 'Ellyse Perry', 'Meg Lanning',
    'Ashleigh Gardner', 'Tahlia McGrath', 'Annabel Sutherland', 'Georgia Wareham',
    'Megan Schutt', 'Alana King', 'Sophie Molineux',
  ],
}

const TEAM_FLAGS: Record<string, string> = {
  IND: '🇮🇳',
  'IND-W': '🇮🇳',
  AUS: '🇦🇺',
  'AUS-W': '🇦🇺',
  MI: '🔵',
  CSK: '🟡',
}

const PITCH_REPORTS: Record<string, string> = {
  'Wankhede Stadium, Mumbai': 'Batting-friendly surface with true bounce and short boundaries. Evening dew favors chasing teams.',
  'M. Chinnaswamy Stadium, Bengaluru': 'High-scoring deck with fast outfield and minimal lateral movement. Bowlers rely on cutters and yorkers.',
  'Narendra Modi Stadium, Ahmedabad': 'Balanced track offering early seam movement under lights and good value for strokes once set.',
  'Eden Gardens, Kolkata': 'Classic sporting pitch with carry for pacers on days 1-2 and turn for spinners later.',
}

function teamFlag(short: string) {
  return TEAM_FLAGS[short] || '🏏'
}

function initials(name: string) {
  return name
    .split(' ')
    .map((p) => p[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()
}

function PlayerAvatar({ name }: { name: string }) {
  return (
    <span className="inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-pitch-500/30 to-sky-500/30 text-[11px] font-black text-white ring-1 ring-white/15">
      {initials(name)}
    </span>
  )
}

export function DashboardPage() {
  const { user } = useAuth()
  const { id: routeMatchId, tab: routeTab } = useParams<{ id?: string; tab?: string }>()
  const navigate = useNavigate()
  const location = useLocation()
  const [searchParams, setSearchParams] = useSearchParams()
  const initialTab =
    location.pathname === '/leaderboard'
      ? 'leaderboard'
      : ((routeTab || searchParams.get('tab')) as MatchTab) || 'live'
  const [activeTab, setActiveTab] = useState<MatchTab>(initialTab)

  const [category, setCategory] = useState<'men' | 'women'>(() =>
    routeMatchId && routeMatchId.includes('women') ? 'women' : 'men'
  )
  const [formatFilter, setFormatFilter] = useState<FormatFilter>('all')
  const [searchQuery, setSearchQuery] = useState(() => searchParams.get('q') || '')
  const [allMatches, setAllMatches] = useState<MatchData[]>([])

  useEffect(() => {
    const q = searchParams.get('q')
    if (q !== null) setSearchQuery(q)
  }, [searchParams])
  const [selectedMatchId, setSelectedMatchId] = useState<string>(routeMatchId || 'demo')
  const lastSeqRef = useRef(0)

  useEffect(() => {
    if (routeMatchId && routeMatchId !== selectedMatchId) {
      setSelectedMatchId(routeMatchId)
      setChat([])
      setBalls([])
      setAiHistory([])
      lastSeqRef.current = 0
      setCategory(routeMatchId.includes('women') ? 'women' : 'men')
    }
  }, [routeMatchId, selectedMatchId])

  useEffect(() => {
    if (location.pathname === '/leaderboard') {
      setActiveTab('leaderboard')
    } else if (routeTab) {
      setActiveTab(routeTab as MatchTab)
    }
  }, [location.pathname, routeTab])
  const [match, setMatch] = useState<MatchData | null>(null)
  const [balls, setBalls] = useState<BallEvent[]>([])
  const [scorecard, setScorecard] = useState<ScorecardData | null>(null)
  const [leaderboard, setLeaderboard] = useState<LeaderboardEntry[]>([])
  const [myPredictions, setMyPredictions] = useState<Prediction[]>([])
  const [chat, setChat] = useState<ChatMsg[]>([])
  const [wsConnected, setWsConnected] = useState(false)

  const [chatText, setChatText] = useState('')
  const [chatError, setChatError] = useState('')
  const chatEndRef = useRef<HTMLDivElement>(null)
  const recentBallsRef = useRef<HTMLDivElement>(null)

  const [question, setQuestion] = useState('')
  const [aiHistory, setAiHistory] = useState<{ q: string; a: string }[]>([])
  const [asking, setAsking] = useState(false)

  const [predBucket, setPredBucket] = useState<'0-5' | '6-10' | '11+'>('6-10')
  const [predMsg, setPredMsg] = useState('')
  const [viewedOverIndex, setViewedOverIndex] = useState<number | null>(null)

  const fetchAll = useCallback(async () => {
    try {
      const [listRes, mRes, bRes, sRes, lRes, cRes] = await Promise.all([
        api.get<MatchData[]>('/api/matches'),
        api.get<MatchData>(`/api/matches/${selectedMatchId}`),
        api.get<{ balls: BallEvent[] }>(`/api/matches/${selectedMatchId}/balls?since=0`),
        api.get<ScorecardData>(`/api/matches/${selectedMatchId}/scorecard`),
        api.get<LeaderboardEntry[]>(`/api/matches/${selectedMatchId}/leaderboard`),
        api.get<{ messages: ChatMsg[] }>(`/api/matches/${selectedMatchId}/chat`),
      ])
      setAllMatches(listRes.data)
      setMatch(mRes.data)
      setBalls(bRes.data.balls.slice().reverse())
      lastSeqRef.current = bRes.data.balls.length > 0 ? bRes.data.balls[bRes.data.balls.length - 1].seq : 0
      setScorecard(sRes.data)
      setLeaderboard(lRes.data)
      setChat(cRes.data.messages)
      if (user) {
        api
          .get<Prediction[]>(`/api/matches/${selectedMatchId}/predictions/me`)
          .then((r) => setMyPredictions(r.data))
          .catch(() => {})
      }
    } catch {
      // handled gracefully
    }
  }, [user, selectedMatchId])

  useEffect(() => {
    fetchAll()
  }, [fetchAll])

  useEffect(() => {
    let ws: WebSocket | null = null
    let timer: ReturnType<typeof setTimeout>
    let pingTimer: ReturnType<typeof setInterval>
    let cancelled = false

    const connect = () => {
      if (cancelled) return
      ws = new WebSocket(getWsUrl(selectedMatchId, lastSeqRef.current))
      ws.onopen = () => {
        setWsConnected(true)
        pingTimer = setInterval(() => {
          if (ws?.readyState === WebSocket.OPEN) ws.send('ping')
        }, 25000)
      }
      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data)
          if (data.type === 'pong') return
          if (data.type === 'reset') {
            lastSeqRef.current = 0
            fetchAll()
            return
          }
          if (data.type === 'chat') {
            if (data.match_id && data.match_id !== selectedMatchId) return
            setChat((prev) => (prev.some((m) => m.id === data.id) ? prev : [...prev, data]))
            return
          }
          if (data.type === 'ball') {
            if (data.seq <= lastSeqRef.current) return
            lastSeqRef.current = data.seq
            setBalls((prev) => [data, ...prev.slice(0, 149)])
            if (data.score) {
              setMatch((prev) =>
                prev
                  ? {
                      ...prev,
                      runs: data.score.runs,
                      wickets: data.score.wickets,
                      legal_balls: data.score.legal_balls,
                      overs: data.score.overs,
                      current_innings: data.score.innings,
                      batting_team: data.score.batting_team,
                      bowling_team: data.score.bowling_team,
                      target: data.score.target,
                      status: data.score.status,
                      striker: data.score.striker,
                      non_striker: data.score.non_striker,
                      current_bowler: data.score.current_bowler,
                      result_summary: data.score.result_summary,
                      last_seq: data.seq,
                    }
                  : prev
              )
            }
            api.get<ScorecardData>(`/api/matches/${selectedMatchId}/scorecard`).then((r) => setScorecard(r.data)).catch(() => {})
            api.get<LeaderboardEntry[]>(`/api/matches/${selectedMatchId}/leaderboard`).then((r) => setLeaderboard(r.data)).catch(() => {})
          }
        } catch {
          // ignore
        }
      }
      ws.onclose = () => {
        setWsConnected(false)
        clearInterval(pingTimer)
        if (!cancelled) timer = setTimeout(connect, 2500)
      }
    }

    connect()
    return () => {
      cancelled = true
      clearTimeout(timer)
      clearInterval(pingTimer)
      ws?.close()
    }
  }, [fetchAll, selectedMatchId])

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [chat.length])

  useEffect(() => {
    if (recentBallsRef.current) {
      recentBallsRef.current.scrollLeft = recentBallsRef.current.scrollWidth
    }
  }, [balls.length, selectedMatchId])

  const changeTab = (t: MatchTab) => {
    setActiveTab(t)
    setSearchParams({ tab: t })
  }

  const switchCategory = (cat: 'men' | 'women') => {
    const targetId = cat === 'men' ? 'demo' : 'demo-women'
    setCategory(cat)
    setSelectedMatchId(targetId)
    setChat([])
    setBalls([])
    setAiHistory([])
    lastSeqRef.current = 0
    navigate(`/match/${targetId}?tab=${activeTab}`)
  }

  const filteredMatches = useMemo(() => {
    const q = searchQuery.trim().toLowerCase()
    return allMatches.filter((m) => {
      const catOk = (m.category || 'men') === category
      if (!catOk) return false
      if (q && !m.title.toLowerCase().includes(q) && !m.team_a.toLowerCase().includes(q) && !m.team_b.toLowerCase().includes(q)) {
        return false
      }
      if (formatFilter === 'all') return true
      const titleLower = m.title.toLowerCase()
      if (formatFilter === 'ipl') return titleLower.includes('ipl')
      if (formatFilter === 'odi') return titleLower.includes('odi')
      if (formatFilter === 'test') return titleLower.includes('test')
      return titleLower.includes('t20') && !titleLower.includes('ipl')
    })
  }, [allMatches, category, formatFilter, searchQuery])

  const highlights = useMemo(() => {
    return balls.filter((b) => b.wicket || b.runs === 4 || b.runs === 6).slice(0, 20)
  }, [balls])

  const formatBallLabel = (b: BallEvent) => {
    if (b.wicket) {
      if (b.wicket_type === 'lbw') return 'LBW'
      return 'W'
    }
    if (b.extra_type === 'wide') return b.extras > 1 ? `WD+${b.extras}` : 'WD'
    if (b.extra_type === 'noball') return b.runs > 0 ? `NB+${b.runs}` : 'NB'
    if (b.extra_type === 'bye') return `${b.extras}B`
    if (b.extra_type === 'legbye') return `${b.extras}LB`
    return String(b.runs)
  }

  const badgeClass = (label: string) => {
    if (label === 'W' || label === 'LBW') return 'bg-red-500 text-white ring-1 ring-red-400/50'
    if (label === '6' || label === '4') return 'bg-pitch-500 text-navy-950 ring-1 ring-pitch-400/50'
    if (label.startsWith('WD') || label.startsWith('NB') || label.endsWith('LB') || label.endsWith('B')) {
      return 'bg-amber-500 text-navy-950 ring-1 ring-amber-400/50'
    }
    return 'bg-navy-800 text-slate-200 ring-1 ring-white/10'
  }

  const submitChat = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!chatText.trim()) return
    setChatError('')
    try {
      await api.post(`/api/matches/${selectedMatchId}/chat`, { text: chatText })
      setChatText('')
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setChatError(msg || 'Failed to send message.')
    }
  }

  const submitAsk = async (qText?: string) => {
    const q = (qText ?? question).trim()
    if (!q) return
    setAsking(true)
    setQuestion('')
    try {
      const res = await api.post<{ answer: string }>(`/api/matches/${selectedMatchId}/ask`, { question: q })
      setAiHistory((prev) => [...prev, { q, a: res.data.answer }])
    } catch {
      setAiHistory((prev) => [...prev, { q, a: 'Unable to fetch answer right now.' }])
    } finally {
      setAsking(false)
    }
  }

  const submitPrediction = async () => {
    if (!match) return
    setPredMsg('')
    const nextOver = Math.floor(match.legal_balls / 6) + 1
    try {
      await api.post(`/api/matches/${selectedMatchId}/predictions`, {
        innings: match.current_innings,
        over: nextOver,
        bucket: predBucket,
      })
      setPredMsg(`Prediction locked for Over ${nextOver + 1} (${predBucket} runs)!`)
      const res = await api.get<Prediction[]>(`/api/matches/${selectedMatchId}/predictions/me`)
      setMyPredictions(res.data)
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setPredMsg(msg || 'Could not submit prediction.')
    }
  }

  const nextPredictOver = match ? Math.floor(match.legal_balls / 6) + 1 : 1

  const topTabs: { id: MatchTab; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
    { id: 'info', label: 'Match Info', icon: Info },
    { id: 'live', label: 'Live Score', icon: Radio },
    { id: 'scorecard', label: 'Scorecard', icon: FileText },
    { id: 'squads', label: 'Squads', icon: Users },
    { id: 'overs', label: 'Overs', icon: Activity },
    { id: 'graphs', label: 'Graphs', icon: BarChart3 },
    { id: 'highlights', label: 'Highlights', icon: Flame },
    { id: 'commentary', label: 'Full Commentary', icon: MessageSquare },
    { id: 'news', label: 'News', icon: Newspaper },
    { id: 'predictions', label: 'Predictions', icon: Sparkles },
    { id: 'leaderboard', label: 'Leaderboard', icon: Trophy },
  ]

  return (
    <div className="mx-auto max-w-[1440px] px-3 py-4 sm:px-6">
      <div className="grid gap-5 lg:grid-cols-[240px_1fr_320px]">
        {/* LEFT SIDEBAR: Formats, Category, Quick Sections, Matches */}
        <aside className="space-y-4">
          <div className="card-surface p-4">
            <p className="mb-2 text-[10px] font-bold uppercase tracking-wider text-slate-400">Category</p>
            <div className="grid grid-cols-2 gap-1.5">
              <button
                onClick={() => switchCategory('men')}
                className={`rounded-lg py-1.5 text-xs font-bold transition ${
                  category === 'men' ? 'bg-pitch-500 text-navy-950' : 'bg-navy-950/70 text-slate-300 hover:text-white'
                }`}
              >
                Men&apos;s
              </button>
              <button
                onClick={() => switchCategory('women')}
                className={`rounded-lg py-1.5 text-xs font-bold transition ${
                  category === 'women' ? 'bg-pitch-500 text-navy-950' : 'bg-navy-950/70 text-slate-300 hover:text-white'
                }`}
              >
                Women&apos;s
              </button>
            </div>

            <p className="mb-2 mt-4 text-[10px] font-bold uppercase tracking-wider text-slate-400">Match Types</p>
            <div className="flex flex-col gap-1">
              {(['all', 't20', 'odi', 'test', 'ipl'] as FormatFilter[]).map((fmt) => (
                <button
                  key={fmt}
                  onClick={() => setFormatFilter(fmt)}
                  className={`flex items-center justify-between rounded-lg px-3 py-1.5 text-xs font-semibold uppercase transition ${
                    formatFilter === fmt
                      ? 'bg-pitch-500/20 text-pitch-400 ring-1 ring-pitch-500/40'
                      : 'text-slate-300 hover:bg-white/5'
                  }`}
                >
                  <span>{fmt === 'all' ? 'All Formats' : fmt}</span>
                </button>
              ))}
            </div>

            <p className="mb-2 mt-4 text-[10px] font-bold uppercase tracking-wider text-slate-400">Sections</p>
            <div className="flex flex-col gap-1">
              <button
                onClick={() => changeTab('leaderboard')}
                className="flex items-center gap-2 rounded-lg px-3 py-1.5 text-xs font-semibold text-slate-300 hover:bg-white/5"
              >
                <Trophy className="h-3.5 w-3.5 text-amber-400" />
                Leaderboard
              </button>
              <button
                onClick={() => changeTab('graphs')}
                className="flex items-center gap-2 rounded-lg px-3 py-1.5 text-xs font-semibold text-slate-300 hover:bg-white/5"
              >
                <BarChart3 className="h-3.5 w-3.5 text-sky-400" />
                Statistics & Graphs
              </button>
            </div>
          </div>

          <div className="card-surface p-3">
            <p className="mb-2 text-[10px] font-bold uppercase tracking-wider text-slate-400">
              {category === 'men' ? "Men's" : "Women's"} Matches ({filteredMatches.length})
            </p>
            <div className="max-h-72 space-y-1.5 overflow-y-auto pr-1">
              {filteredMatches.map((m) => (
                <button
                  key={m.id}
                  onClick={() => {
                    setSelectedMatchId(m.id)
                    lastSeqRef.current = 0
                  }}
                  className={`w-full rounded-xl border p-2.5 text-left text-[11px] transition ${
                    selectedMatchId === m.id
                      ? 'border-pitch-500/50 bg-pitch-500/10'
                      : 'border-white/5 bg-navy-950/60 hover:border-white/20'
                  }`}
                >
                  <div className="flex items-center justify-between">
                    <span className="font-bold text-white">
                      {teamFlag(m.team_a_short)} {m.team_a_short} vs {teamFlag(m.team_b_short)} {m.team_b_short}
                    </span>
                    <span
                      className={`rounded px-1.5 py-0.5 text-[9px] font-bold uppercase ${
                        m.status === 'live'
                          ? 'bg-pitch-500/20 text-pitch-400'
                          : m.status === 'upcoming'
                          ? 'bg-sky-500/20 text-sky-300'
                          : 'bg-white/10 text-slate-300'
                      }`}
                    >
                      {m.status}
                    </span>
                  </div>
                  <p className="mt-0.5 truncate text-[10px] text-slate-400">{m.scheduled_time || m.venue}</p>
                </button>
              ))}
            </div>
          </div>
        </aside>

        {/* CENTER COLUMN: Match Name Header + Horizontal Cricbuzz Tabs + Content */}
        <main className="min-w-0 space-y-4">
          {formatFilter !== 'all' && (
            <div className="card-surface p-5">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="text-sm font-black uppercase tracking-wider text-pitch-400">
                  {category === 'men' ? "Men's" : "Women's"} {formatFilter.toUpperCase()} Matches ({filteredMatches.length})
                </h2>
                <button
                  onClick={() => setFormatFilter('all')}
                  className="text-xs font-semibold text-slate-400 hover:text-white"
                >
                  Clear Filter ×
                </button>
              </div>
              {filteredMatches.length === 0 ? (
                <p className="text-xs text-slate-400">No {formatFilter.toUpperCase()} matches found.</p>
              ) : (
                <div className="grid gap-3 sm:grid-cols-2">
                  {filteredMatches.map((m) => (
                    <button
                      key={m.id}
                      onClick={() => {
                        setSelectedMatchId(m.id)
                        setChat([])
                        setBalls([])
                        setAiHistory([])
                        lastSeqRef.current = 0
                        setFormatFilter('all')
                      }}
                      className="rounded-xl border border-white/10 bg-navy-950/60 p-3.5 text-left transition hover:border-pitch-500/50"
                    >
                      <div className="flex items-center justify-between">
                        <span className="text-xs font-bold text-white">
                          {teamFlag(m.team_a_short)} {m.team_a} vs {teamFlag(m.team_b_short)} {m.team_b}
                        </span>
                        <span
                          className={`rounded px-1.5 py-0.5 text-[9px] font-bold uppercase ${
                            m.status === 'live'
                              ? 'bg-pitch-500/20 text-pitch-400'
                              : m.status === 'upcoming'
                              ? 'bg-sky-500/20 text-sky-300'
                              : 'bg-white/10 text-slate-300'
                          }`}
                        >
                          {m.status}
                        </span>
                      </div>
                      <p className="mt-1 text-[11px] text-slate-400">{m.scheduled_time || m.venue}</p>
                      {m.result_summary && (
                        <p className="mt-1 text-[11px] font-semibold text-pitch-400">{m.result_summary}</p>
                      )}
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}

          <div className="card-surface overflow-hidden">
            {/* Top Match Name Bar */}
            <div className="border-b border-white/10 px-5 py-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h1 className="text-lg font-black tracking-tight text-white sm:text-xl">
                  {match?.title || 'Loading match...'}
                </h1>
                <div className="flex items-center gap-2">
                  <span className={`h-2 w-2 rounded-full ${wsConnected ? 'bg-pitch-400 live-dot' : 'bg-amber-400'}`} />
                  <span className="text-[10px] font-bold uppercase tracking-wider text-pitch-400">
                    {match?.source_type || 'SIMULATED'}
                  </span>
                </div>
              </div>
              <p className="mt-1 text-xs text-slate-400">{match?.venue} • {match?.scheduled_time || match?.status}</p>
            </div>

            {/* Horizontal Cricbuzz-Style Sub Navigation */}
            <div className="flex gap-1 overflow-x-auto border-b border-white/10 px-3 py-2">
              {topTabs.map(({ id, label, icon: Icon }) => (
                <button
                  key={id}
                  onClick={() => changeTab(id)}
                  className={`flex shrink-0 items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-bold transition ${
                    activeTab === id
                      ? 'bg-pitch-500 text-navy-950'
                      : 'text-slate-300 hover:bg-white/5 hover:text-white'
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  {label}
                </button>
              ))}
            </div>

            {/* Score Banner */}
            {match && (
              <>
              {match.status === 'completed' && match.result_summary && (
                <div className="border-b border-pitch-500/20 bg-pitch-500/10 px-5 py-3">
                  <p className="text-lg font-black tracking-tight text-pitch-400">
                    🏆 {match.result_summary.split(' won ')[0]} WON
                  </p>
                  <p className="text-xs font-semibold text-slate-200">
                    {match.result_summary}
                    {match.first_innings_runs !== null && (
                      <span className="ml-2 text-slate-400">
                        • 1st Inn: {match.first_innings_runs}/{match.first_innings_wickets} • Final: {match.runs}/{match.wickets} ({match.overs} ov)
                      </span>
                    )}
                  </p>
                </div>
              )}
              <div className="grid gap-4 px-5 py-4 sm:grid-cols-2">
                <div>
                  <p className="text-[11px] font-semibold uppercase tracking-wider text-slate-400">
                    {teamFlag(match.team_a_short)} {match.team_a} vs {teamFlag(match.team_b_short)} {match.team_b} • Inn {match.current_innings}
                  </p>
                  <div className="mt-1 flex items-baseline gap-2.5">
                    <span className="text-4xl font-black text-white">
                      {match.batting_team === match.team_a ? match.team_a_short : match.team_b_short} {match.runs}/{match.wickets}
                    </span>
                    <span className="text-base font-bold text-pitch-400">({match.overs} ov)</span>
                  </div>
                  <div className="mt-1 flex flex-wrap gap-3 text-xs text-slate-300">
                    <span>CRR: <strong>{match.run_rate.toFixed(2)}</strong></span>
                    {match.target && (
                      <>
                        <span>Target: <strong className="text-amber-300">{match.target}</strong></span>
                        <span>RRR: <strong className="text-amber-300">{(match.required_run_rate ?? 0).toFixed(2)}</strong></span>
                      </>
                    )}
                  </div>
                </div>
                <div className="flex flex-col justify-center gap-1.5 text-xs">
                  <div className="flex items-center justify-between">
                    <span className="flex items-center gap-2 text-white">
                      <PlayerAvatar name={match.striker || 'ST'} />
                      <strong>{match.striker || '—'} *</strong>
                    </span>
                    <span className="text-[10px] text-pitch-400">Striker</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="flex items-center gap-2 text-slate-300">
                      <PlayerAvatar name={match.non_striker || 'NS'} />
                      {match.non_striker || '—'}
                    </span>
                    <span className="text-[10px] text-slate-400">Non-Striker</span>
                  </div>
                  <div className="flex items-center justify-between border-t border-white/10 pt-1.5">
                    <span className="flex items-center gap-2 text-pitch-400">
                      <PlayerAvatar name={match.current_bowler || 'BW'} />
                      <strong>{match.current_bowler || '—'}</strong>
                    </span>
                    <span className="text-[10px] text-slate-400">Bowler</span>
                  </div>
                </div>
              </div>

              {/* Continuous Horizontal Scrolling Balls Strip with Over Numbers */}
              <div className="border-t border-white/10 bg-navy-950/60 px-5 py-2.5">
                <div className="mb-1.5 flex items-center justify-between text-[11px]">
                  <span className="font-bold uppercase tracking-wider text-slate-400">
                    Recent balls • <strong className="text-pitch-400">OVER {match.overs}</strong>
                  </span>
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => recentBallsRef.current?.scrollBy({ left: -240, behavior: 'smooth' })}
                      title="Scroll left to previous overs"
                      className="inline-flex h-6 w-6 items-center justify-center rounded-md border border-white/10 bg-navy-900 text-slate-200 hover:border-pitch-500/50"
                    >
                      <ChevronLeft className="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      onClick={() => recentBallsRef.current?.scrollBy({ left: 240, behavior: 'smooth' })}
                      title="Scroll right to live ball"
                      className="inline-flex h-6 w-6 items-center justify-center rounded-md border border-white/10 bg-navy-900 text-slate-200 hover:border-pitch-500/50"
                    >
                      <ChevronRight className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
                <div ref={recentBallsRef} className="flex w-full max-w-full gap-2 overflow-x-auto pb-1">
                  {balls.length === 0 && (
                    <span className="text-xs text-slate-500">Waiting for deliveries...</span>
                  )}
                  {balls.slice().reverse().map((b) => {
                    const lbl = formatBallLabel(b)
                    const overNum = `${b.over_number ?? b.over ?? 0}.${b.ball_number ?? b.ball ?? 1}`
                    return (
                      <div key={b.seq} className="flex shrink-0 flex-col items-center gap-0.5">
                        <span className="text-[9px] font-semibold text-slate-400">{overNum}</span>
                        <span
                          title={`${overNum} — ${b.commentary}`}
                          className={`inline-flex h-7 min-w-[30px] items-center justify-center rounded-md px-1.5 text-[11px] font-black ${badgeClass(lbl)}`}
                        >
                          {lbl}
                        </span>
                      </div>
                    )
                  })}
                </div>
              </div>
              </>
            )}
          </div>

          {/* TAB CONTENT */}
          {activeTab === 'info' && match && (
            <div className="card-surface space-y-4 p-5 text-sm">
              <h2 className="font-bold text-white">Match Info & Pitch Report</h2>
              <dl className="grid gap-3 sm:grid-cols-2">
                <div><dt className="text-xs text-slate-400">Match</dt><dd className="font-semibold text-white">{teamFlag(match.team_a_short)} {match.team_a} vs {teamFlag(match.team_b_short)} {match.team_b}</dd></div>
                <div><dt className="text-xs text-slate-400">Category</dt><dd className="uppercase text-pitch-400">{match.category}</dd></div>
                <div><dt className="text-xs text-slate-400">Stadium / Location</dt><dd className="text-slate-200">{match.venue}</dd></div>
                <div><dt className="text-xs text-slate-400">Schedule / Status</dt><dd className="capitalize text-slate-200">{match.scheduled_time || match.status}</dd></div>
                <div><dt className="text-xs text-slate-400">Overs Limit</dt><dd className="text-slate-200">{match.overs_limit} overs</dd></div>
                <div><dt className="text-xs text-slate-400">Data Source</dt><dd className="text-amber-300">{match.source_type}</dd></div>
              </dl>
              <div className="rounded-xl border border-pitch-500/20 bg-pitch-500/5 p-3.5 text-xs">
                <p className="font-bold uppercase tracking-wider text-pitch-400">Pitch Report</p>
                <p className="mt-1 text-slate-200">
                  {PITCH_REPORTS[match.venue || ''] || 'Balanced cricket pitch offering equal opportunity for both batters and bowlers.'}
                </p>
              </div>
            </div>
          )}

          {(activeTab === 'live' || activeTab === 'commentary') && (
            <div className="card-surface p-5">
              <h2 className="mb-3 text-sm font-bold uppercase tracking-wider text-slate-300">
                {activeTab === 'live' ? 'Live Ball-by-Ball' : 'Full Commentary'}
              </h2>
              <div className="max-h-[480px] space-y-2.5 overflow-y-auto pr-1">
                {balls.length === 0 && <p className="text-sm text-slate-400">No deliveries recorded yet.</p>}
                {balls.map((b) => {
                  const lbl = formatBallLabel(b)
                  return (
                    <div key={b.seq} className="flex items-start gap-3 rounded-xl border border-white/5 bg-navy-950/60 p-3">
                      <span className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-xs font-extrabold ${badgeClass(lbl)}`}>
                        {lbl}
                      </span>
                      <div className="flex-1 text-xs">
                        <div className="flex items-center justify-between text-slate-400">
                          <span><strong className="text-white">{b.bowler}</strong> to <strong className="text-white">{b.batter}</strong></span>
                          <span>{(b.over_number ?? b.over ?? 0)}.{b.ball_number ?? b.ball ?? 1}</span>
                        </div>
                        <p className="mt-1 text-sm text-slate-200">{b.commentary}</p>
                      </div>
                    </div>
                  )
                })}
              </div>
            </div>
          )}

          {activeTab === 'scorecard' && scorecard && (
            <div className="space-y-4">
              <div className="card-surface overflow-x-auto p-5">
                <div className="mb-3 flex items-center justify-between">
                  <h2 className="text-sm font-bold uppercase tracking-wider text-white">
                    {match?.batting_team || 'Batting'}
                  </h2>
                  <span className="text-sm font-black text-pitch-400">
                    {scorecard.total_runs}-{scorecard.total_wickets} ({scorecard.overs} Ov)
                  </span>
                </div>
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-white/10 text-slate-400">
                    <tr><th className="pb-2">Batter</th><th className="pb-2">R</th><th className="pb-2">B</th><th className="pb-2">4s</th><th className="pb-2">6s</th><th className="pb-2">SR</th></tr>
                  </thead>
                  <tbody className="divide-y divide-white/5">
                    {scorecard.batting.map((b) => (
                      <tr key={b.player}>
                        <td className="py-2">
                          <div className="flex items-center gap-2">
                            <PlayerAvatar name={b.player} />
                            <div>
                              <div className="font-semibold text-white">{b.player}</div>
                              <div className="text-[11px] text-slate-400">{b.dismissal}</div>
                            </div>
                          </div>
                        </td>
                        <td className="py-2 font-bold text-pitch-400">{b.runs}</td>
                        <td className="py-2">{b.balls}</td>
                        <td className="py-2">{b.fours}</td>
                        <td className="py-2">{b.sixes}</td>
                        <td className="py-2">{b.strike_rate.toFixed(2)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
                <div className="mt-3 space-y-1.5 border-t border-white/10 pt-3 text-xs">
                  <div className="flex justify-between">
                    <span className="font-semibold text-slate-300">Extras</span>
                    <span className="text-slate-200">
                      <strong>{scorecard.extras.total}</strong> (b {scorecard.extras.bye}, lb {scorecard.extras.legbye}, w {scorecard.extras.wide}, nb {scorecard.extras.noball})
                    </span>
                  </div>
                  <div className="flex justify-between font-bold text-white">
                    <span>Total</span>
                    <span>
                      {scorecard.total_runs}-{scorecard.total_wickets} ({scorecard.overs} Overs)
                    </span>
                  </div>
                </div>
              </div>

              <div className="card-surface overflow-x-auto p-5">
                <h2 className="mb-3 text-sm font-bold uppercase tracking-wider text-slate-300">Bowling</h2>
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-white/10 text-slate-400">
                    <tr>
                      <th className="pb-2">Bowler</th>
                      <th className="pb-2">O</th>
                      <th className="pb-2">M</th>
                      <th className="pb-2">R</th>
                      <th className="pb-2">W</th>
                      <th className="pb-2">NB</th>
                      <th className="pb-2">WD</th>
                      <th className="pb-2">ECO</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-white/5">
                    {scorecard.bowling.map((b) => (
                      <tr key={b.player}>
                        <td className="py-2">
                          <div className="flex items-center gap-2">
                            <PlayerAvatar name={b.player} />
                            <div>
                              <div className="font-semibold text-white">{b.player}</div>
                              {b.over_by_over && b.over_by_over.length > 0 && (
                                <div className="mt-1 flex flex-wrap gap-1">
                                  {b.over_by_over.map((ov) => (
                                    <span key={ov.over} className="rounded bg-white/5 px-1.5 py-0.5 text-[10px] text-slate-300">
                                      O{ov.over}: {ov.runs}r/{ov.wickets}w
                                    </span>
                                  ))}
                                </div>
                              )}
                            </div>
                          </div>
                        </td>
                        <td className="py-2">{b.overs}</td>
                        <td className="py-2">{b.maidens}</td>
                        <td className="py-2">{b.runs}</td>
                        <td className="py-2 font-bold text-pitch-400">{b.wickets}</td>
                        <td className="py-2">{b.noballs}</td>
                        <td className="py-2">{b.wides}</td>
                        <td className="py-2">{b.economy.toFixed(2)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {scorecard.fall_of_wickets && scorecard.fall_of_wickets.length > 0 && (
                <div className="card-surface overflow-x-auto p-5">
                  <h2 className="mb-3 text-sm font-bold uppercase tracking-wider text-slate-300">
                    Fall of Wickets
                  </h2>
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-white/10 text-slate-400">
                      <tr><th className="pb-2">Batter</th><th className="pb-2">Score</th><th className="pb-2">Over</th></tr>
                    </thead>
                    <tbody className="divide-y divide-white/5">
                      {scorecard.fall_of_wickets.map((f) => (
                        <tr key={f.wicket}>
                          <td className="py-2 font-semibold text-white">{f.player}</td>
                          <td className="py-2 text-red-400 font-bold">{f.runs}-{f.wicket}</td>
                          <td className="py-2 text-slate-300">{f.over}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
          )}

          {activeTab === 'squads' && match && (
            <div className="grid gap-4 sm:grid-cols-2">
              {[match.team_a, match.team_b].map((teamName) => {
                const xi = TEAM_PLAYING_XI[teamName] || []
                return (
                  <div key={teamName} className="card-surface p-5">
                    <h2 className="mb-3 text-sm font-bold text-white">
                      {teamName} — Playing XI ({xi.length})
                    </h2>
                    <div className="space-y-2">
                      {xi.length > 0 ? (
                        xi.map((player, idx) => (
                          <div key={player} className="flex items-center gap-2.5 rounded-lg bg-navy-950/50 px-2.5 py-1.5 text-xs">
                            <span className="w-4 text-[10px] font-bold text-slate-400">{idx + 1}</span>
                            <PlayerAvatar name={player.replace(/ \(.+\)/, '')} />
                            <span className="font-semibold text-slate-200">{player}</span>
                          </div>
                        ))
                      ) : (
                        <p className="text-xs text-slate-400">Playing XI not announced yet.</p>
                      )}
                    </div>
                  </div>
                )
              })}
            </div>
          )}

          {activeTab === 'overs' && scorecard && (
            <div className="grid gap-3 sm:grid-cols-2">
              {scorecard.over_summaries.slice().reverse().map((ov) => (
                <div key={ov.over} className="card-surface p-4">
                  <div className="flex items-center justify-between border-b border-white/10 pb-2">
                    <span className="text-sm font-black text-white">OVER {ov.over}</span>
                    <span className="text-xs font-semibold text-pitch-400">{ov.runs} runs, {ov.wickets} wkt</span>
                  </div>
                  <div className="mt-3 flex flex-wrap gap-1.5">
                    {ov.balls.map((b) => (
                      <span key={b.seq} className={`flex h-7 w-7 items-center justify-center rounded-full text-[11px] font-bold ${badgeClass(b.label)}`}>
                        {b.label}
                      </span>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          )}

          {activeTab === 'graphs' && scorecard && (
            <div className="space-y-4">
              <div className="card-surface p-5">
                <h2 className="mb-3 text-sm font-bold uppercase tracking-wider text-slate-300">
                  Team Comparison (Line Chart)
                </h2>
                <div className="h-60 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart
                      data={scorecard.over_summaries.map((ov) => ({
                        over: ov.over,
                        [match?.batting_team || 'Team A']: ov.cumulative_runs,
                        [match?.bowling_team || 'Team B']: match?.first_innings_runs
                          ? Math.round((match.first_innings_runs / Math.max(scorecard.over_summaries.length, 1)) * ov.over)
                          : Math.round(ov.cumulative_runs * 0.9),
                      }))}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis dataKey="over" stroke="#94a3b8" fontSize={12} />
                      <YAxis stroke="#94a3b8" fontSize={12} />
                      <Tooltip contentStyle={{ backgroundColor: '#090e20', borderColor: '#1e293b', color: '#fff' }} />
                      <Legend />
                      <Line type="monotone" dataKey={match?.batting_team || 'Team A'} stroke="#00e676" strokeWidth={2.5} dot={{ r: 3 }} />
                      <Line type="monotone" dataKey={match?.bowling_team || 'Team B'} stroke="#38bdf8" strokeWidth={2} strokeDasharray="4 4" />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="card-surface p-5">
                <h2 className="mb-3 text-sm font-bold uppercase tracking-wider text-slate-300">
                  Over-by-Over Runs (Manhattan)
                </h2>
                <div className="h-56 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={scorecard.over_summaries}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis dataKey="over" stroke="#94a3b8" fontSize={12} />
                      <YAxis stroke="#94a3b8" fontSize={12} />
                      <Tooltip contentStyle={{ backgroundColor: '#090e20', borderColor: '#1e293b', color: '#fff' }} />
                      <Bar dataKey="runs" fill="#00e676" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          )}

          {activeTab === 'highlights' && (
            <div className="space-y-4">
              {/* Recommended Match Videos (JioHotstar) */}
              <div className="card-surface p-5">
                <h2 className="mb-3 text-sm font-bold uppercase tracking-wider text-slate-300">
                  Recommended Videos • Watch on JioHotstar
                </h2>
                <div className="grid gap-3 sm:grid-cols-2">
                  {[
                    { title: `${match?.team_a || 'India'} vs ${match?.team_b || 'Australia'} — Match Preview`, duration: '03:32', tag: 'PREVIEW' },
                    { title: `${match?.team_a || 'India'} vs ${match?.team_b || 'Australia'} — Full Highlights`, duration: '12:00', tag: 'HIGHLIGHTS' },
                  ].map((v) => (
                    <a
                      key={v.title}
                      href="https://www.hotstar.com/in/sports/cricket"
                      target="_blank"
                      rel="noopener noreferrer"
                      className="group flex items-center justify-between gap-3 rounded-xl border border-white/10 bg-navy-950/70 p-3.5 transition hover:border-sky-500/50"
                    >
                      <div className="min-w-0">
                        <span className="rounded bg-sky-500/20 px-1.5 py-0.5 text-[9px] font-bold text-sky-300">
                          {v.tag}
                        </span>
                        <p className="mt-1 truncate text-xs font-bold text-white group-hover:text-sky-300">
                          {v.title}
                        </p>
                        <p className="mt-0.5 text-[11px] text-slate-400">Open on JioHotstar</p>
                      </div>
                      <div className="flex h-12 w-20 shrink-0 flex-col items-center justify-center rounded-lg bg-gradient-to-br from-navy-800 to-sky-900/60 ring-1 ring-white/10">
                        <Play className="h-4 w-4 fill-white text-white" />
                        <span className="mt-0.5 text-[10px] font-bold text-white">{v.duration}</span>
                      </div>
                    </a>
                  ))}
                </div>
              </div>

              <div className="card-surface p-5">
                <h2 className="mb-3 text-sm font-bold uppercase tracking-wider text-slate-300">
                  Key Moments (4s, 6s & Wickets)
                </h2>
                <div className="space-y-2">
                  {highlights.length === 0 && <p className="text-xs text-slate-400">No boundaries or wickets yet.</p>}
                  {highlights.map((b) => (
                    <div key={b.seq} className="flex items-center gap-3 rounded-xl border border-white/5 bg-navy-950/60 p-3 text-xs">
                      <span className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-full font-bold ${badgeClass(formatBallLabel(b))}`}>
                        {formatBallLabel(b)}
                      </span>
                      <span className="text-slate-200">{b.commentary}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          )}

          {activeTab === 'news' && (
            <div className="card-surface p-5 space-y-3">
              <h2 className="text-sm font-bold uppercase tracking-wider text-slate-300">Match Updates</h2>
              <div className="rounded-xl border border-white/5 bg-navy-950/60 p-3.5 text-xs">
                <p className="font-bold text-white">{match?.title} — Live Simulation Active</p>
                <p className="mt-1 text-slate-400">
                  Current score: {match?.batting_team} {match?.runs}/{match?.wickets} ({match?.overs} overs).
                  Data source: {match?.source_type}.
                </p>
              </div>
              <div className="rounded-xl border border-white/5 bg-navy-950/60 p-3.5 text-xs">
                <p className="font-bold text-white">Cricsheet Historical Data Importer Ready</p>
                <p className="mt-1 text-slate-400">
                  Use <code>backend/scripts/import_cricsheet.py</code> to import genuine IPL, WPL, T20I, ODI, and Test archives.
                </p>
              </div>
            </div>
          )}

          {activeTab === 'predictions' && (
            <div className="card-surface p-5">
              <h2 className="text-sm font-bold uppercase tracking-wider text-slate-300">
                Predict Over {nextPredictOver + 1} Runs
              </h2>
              <div className="mt-4 flex flex-wrap gap-2">
                {(['0-5', '6-10', '11+'] as const).map((bucket) => (
                  <button
                    key={bucket}
                    onClick={() => setPredBucket(bucket)}
                    className={`rounded-xl px-4 py-2 text-xs font-bold ${
                      predBucket === bucket ? 'bg-pitch-500 text-navy-950' : 'border border-white/10 bg-navy-950 text-slate-200'
                    }`}
                  >
                    {bucket} runs
                  </button>
                ))}
                <button
                  onClick={submitPrediction}
                  className="rounded-xl bg-white px-4 py-2 text-xs font-bold text-navy-950"
                >
                  Lock Prediction
                </button>
              </div>
              {predMsg && <p className="mt-3 text-xs font-semibold text-pitch-400">{predMsg}</p>}
              <div className="mt-4 space-y-1.5 text-xs">
                {myPredictions.map((p) => (
                  <div key={p.id} className="flex justify-between rounded-lg bg-navy-950/60 px-3 py-2">
                    <span>Over {p.over_number + 1} • <strong>{p.bucket}</strong></span>
                    <span className="capitalize text-pitch-400">{p.result}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          {activeTab === 'leaderboard' && (
            <div className="card-surface p-5">
              <h2 className="mb-3 text-sm font-bold uppercase tracking-wider text-slate-300">Fan Leaderboard</h2>
              {leaderboard.length === 0 ? (
                <p className="text-xs text-slate-400">No scored predictions yet. Submit a prediction for the next over to appear here!</p>
              ) : (
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-white/10 text-slate-400">
                    <tr><th className="pb-2">Rank</th><th className="pb-2">Fan</th><th className="pb-2">Points</th><th className="pb-2">Accuracy</th></tr>
                  </thead>
                  <tbody className="divide-y divide-white/5">
                    {leaderboard.map((e) => (
                      <tr key={e.user_id} className={e.user_id === user?.id ? 'bg-pitch-500/10' : ''}>
                        <td className="py-2 font-black text-amber-400">#{e.rank}</td>
                        <td className="py-2 font-semibold text-white">{e.username}</td>
                        <td className="py-2 font-bold text-pitch-400">{e.total_points}</td>
                        <td className="py-2">{e.accuracy}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
          )}
        </main>

        {/* RIGHT PANEL: Ask the Match AI + Live Fan Chat */}
        <aside className="space-y-4">
          <div className="card-surface p-4">
            <div className="flex items-center gap-2 border-b border-white/10 pb-2.5">
              <Bot className="h-4 w-4 text-pitch-400" />
              <h2 className="text-sm font-bold text-white">Ask the Match (AI)</h2>
            </div>
            <div className="mt-2.5 flex flex-wrap gap-1">
              {['Top scorer?', 'Current score?', 'Most wickets?'].map((q) => (
                <button
                  key={q}
                  onClick={() => submitAsk(q)}
                  className="rounded-lg border border-white/10 bg-navy-950 px-2 py-1 text-[10px] text-slate-300 hover:border-pitch-500/40"
                >
                  {q}
                </button>
              ))}
            </div>
            <div className="mt-2.5 max-h-40 space-y-2 overflow-y-auto text-xs">
              {aiHistory.map((item, i) => (
                <div key={i}>
                  <p className="font-semibold text-pitch-300">Q: {item.q}</p>
                  <p className="mt-0.5 rounded bg-navy-950/70 p-2 text-slate-200">{item.a}</p>
                </div>
              ))}
            </div>
            <form onSubmit={(e) => { e.preventDefault(); submitAsk() }} className="mt-2.5 flex gap-2">
              <input
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="Ask about stats..."
                className="flex-1 rounded-xl border border-white/10 bg-navy-950 px-3 py-2 text-xs text-white outline-none focus:border-pitch-500"
              />
              <button type="submit" disabled={asking} className="rounded-xl bg-pitch-500 px-3 py-2 text-navy-950">
                <Send className="h-3.5 w-3.5" />
              </button>
            </form>
          </div>

          <div className="card-surface flex h-[380px] flex-col p-4">
            <div className="flex items-center justify-between border-b border-white/10 pb-2.5">
              <div className="flex items-center gap-2">
                <MessageSquare className="h-4 w-4 text-pitch-400" />
                <h2 className="text-sm font-bold text-white">Live Fan Chat</h2>
              </div>
              <span className="text-[10px] text-slate-400">Moderated</span>
            </div>
            <div className="mt-2.5 flex-1 space-y-2 overflow-y-auto pr-1 text-xs">
              {chat.map((m) => (
                <div key={m.id} className="rounded-lg bg-navy-950/60 px-3 py-2">
                  <span className="font-bold text-pitch-400">{m.username}: </span>
                  <span className="text-slate-200">{m.text}</span>
                </div>
              ))}
              <div ref={chatEndRef} />
            </div>
            {chatError && <p className="mt-1 text-[11px] text-red-400">{chatError}</p>}
            <form onSubmit={submitChat} className="mt-2 flex items-center gap-2">
              <EmojiPicker onSelect={(emoji) => setChatText((prev) => `${prev}${emoji}`)} />
              <input
                value={chatText}
                onChange={(e) => setChatText(e.target.value)}
                placeholder="Say something or pick emoji..."
                className="flex-1 rounded-xl border border-white/10 bg-navy-950 px-3 py-2 text-xs text-white outline-none focus:border-pitch-500"
              />
              <button type="submit" className="rounded-xl bg-pitch-500 px-3 py-2 text-navy-950">
                <Send className="h-3.5 w-3.5" />
              </button>
            </form>
          </div>
        </aside>
      </div>
    </div>
  )
}
