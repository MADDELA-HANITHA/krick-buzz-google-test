import { useEffect, useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import { Activity, LogOut, Moon, Search, Shield, Sun, Trophy, User } from 'lucide-react'
import { useAuth } from '../context/AuthContext'

export function Navbar() {
  const { user, logout } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const [light, setLight] = useState(() => localStorage.getItem('krikbuzz_theme') === 'light')
  const [navQuery, setNavQuery] = useState('')

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault()
    const q = navQuery.trim()
    navigate(q ? `/dashboard?q=${encodeURIComponent(q)}` : '/dashboard')
  }

  useEffect(() => {
    const root = document.documentElement
    if (light) {
      root.classList.add('light')
      localStorage.setItem('krikbuzz_theme', 'light')
    } else {
      root.classList.remove('light')
      localStorage.setItem('krikbuzz_theme', 'dark')
    }
  }, [light])

  const handleLogout = () => {
    logout()
    navigate('/')
  }

  return (
    <header className="sticky top-0 z-40 border-b border-white/10 bg-navy-950/90 backdrop-blur-md">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3 sm:px-6">
        <Link to="/" className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-pitch-500/20 text-pitch-400 ring-1 ring-pitch-500/40">
            <Activity className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="text-lg font-extrabold tracking-tight text-white">Krikbuzz</span>
              <span className="rounded bg-pitch-500 px-1.5 py-0.5 text-[10px] font-bold uppercase text-navy-950">
                Live
              </span>
            </div>
            <p className="hidden text-[10px] text-slate-400 sm:block">DEMO SIMULATION • AI MATCH CENTRE</p>
          </div>
        </Link>

        <form onSubmit={handleSearch} className="hidden flex-1 max-w-xs px-4 md:block">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
            <input
              type="text"
              value={navQuery}
              onChange={(e) => setNavQuery(e.target.value)}
              placeholder="Search matches..."
              className="w-full rounded-full border border-white/10 bg-navy-900/90 py-1.5 pl-8 pr-3 text-xs text-white outline-none focus:border-pitch-500"
            />
          </div>
        </form>

        <nav className="flex items-center gap-1.5 sm:gap-3">
          {user && (
            <>
              <Link
                to="/matches/live"
                className={`rounded-lg px-2.5 py-1.5 text-xs font-semibold transition ${
                  location.pathname === '/matches/live'
                    ? 'bg-[#009270]/20 text-pitch-400'
                    : 'text-slate-300 hover:bg-white/5 hover:text-white'
                }`}
              >
                Live
              </Link>
              <Link
                to="/matches/upcoming"
                className={`hidden rounded-lg px-2.5 py-1.5 text-xs font-semibold transition sm:inline-block ${
                  location.pathname === '/matches/upcoming'
                    ? 'bg-[#009270]/20 text-pitch-400'
                    : 'text-slate-300 hover:bg-white/5 hover:text-white'
                }`}
              >
                Upcoming
              </Link>
              <Link
                to="/matches/completed"
                className={`hidden rounded-lg px-2.5 py-1.5 text-xs font-semibold transition sm:inline-block ${
                  location.pathname === '/matches/completed'
                    ? 'bg-[#009270]/20 text-pitch-400'
                    : 'text-slate-300 hover:bg-white/5 hover:text-white'
                }`}
              >
                Completed
              </Link>
              <Link
                to="/leaderboard"
                className="hidden items-center gap-1 rounded-lg px-2.5 py-1.5 text-xs font-semibold text-slate-300 transition hover:bg-white/5 hover:text-white md:flex"
              >
                <Trophy className="h-3.5 w-3.5 text-amber-400" />
                Leaderboard
              </Link>
            </>
          )}
          <button
            onClick={() => setLight((v) => !v)}
            title={light ? 'Switch to Dark Mode' : 'Switch to Light Mode'}
            className="flex items-center gap-1 rounded-lg border border-white/10 px-2.5 py-1.5 text-xs font-medium text-slate-300 transition hover:bg-white/5"
          >
            {light ? <Moon className="h-3.5 w-3.5" /> : <Sun className="h-3.5 w-3.5 text-amber-400" />}
            <span className="hidden sm:inline">{light ? 'Dark' : 'Light'}</span>
          </button>
          {user?.role === 'admin' && (
            <Link
              to="/admin"
              className={`flex items-center gap-1 rounded-lg px-3 py-1.5 text-sm font-medium transition ${
                location.pathname === '/admin'
                  ? 'bg-amber-500/15 text-amber-300'
                  : 'text-amber-400 hover:bg-amber-500/10'
              }`}
            >
              <Shield className="h-4 w-4" />
              Admin
            </Link>
          )}

          {user ? (
            <div className="flex items-center gap-2 border-l border-white/10 pl-3">
              <span className="hidden items-center gap-1.5 text-xs text-slate-300 md:flex">
                <User className="h-3.5 w-3.5 text-pitch-400" />
                {user.name}
              </span>
              <button
                onClick={handleLogout}
                className="flex items-center gap-1 rounded-lg border border-white/10 px-2.5 py-1.5 text-xs font-medium text-slate-300 hover:border-red-500/40 hover:text-red-300"
              >
                <LogOut className="h-3.5 w-3.5" />
                Logout
              </button>
            </div>
          ) : (
            <div className="flex items-center gap-2">
              <Link
                to="/login"
                className="rounded-lg px-3 py-1.5 text-sm font-medium text-slate-200 hover:bg-white/5"
              >
                Login
              </Link>
              <Link
                to="/signup"
                className="rounded-lg bg-pitch-500 px-3.5 py-1.5 text-sm font-bold text-navy-950 transition hover:bg-pitch-400"
              >
                Sign Up
              </Link>
            </div>
          )}
        </nav>
      </div>
    </header>
  )
}
