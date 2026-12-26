import React, { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'

export function LoginPage() {
  const { login } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setSubmitting(true)
    try {
      await login(email, password)
      const isAdminEmail = email.trim().toLowerCase() === 'admin@krikbuzz.local'
      navigate(isAdminEmail ? '/admin' : '/dashboard')
    } catch (err: unknown) {
      const e = err as { code?: string; response?: { data?: { detail?: string } } }
      if (e?.code === 'ECONNABORTED') {
        setError('Backend request timed out. Make sure FastAPI is running on http://localhost:8000.')
      } else if (!e?.response) {
        setError('Cannot reach backend server. Start uvicorn main:app --reload --port 8000 in backend/.')
      } else {
        setError(e.response.data?.detail || 'Invalid email or password.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="mx-auto flex min-h-[calc(100vh-80px)] max-w-md items-center px-4 py-12">
      <div className="card-surface w-full p-8">
        <h1 className="text-2xl font-black text-white">Welcome back</h1>
        <p className="mt-1 text-sm text-slate-400">Sign in to predict overs, chat, and track the leaderboard.</p>

        {error && (
          <div className="mt-4 rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-2.5 text-sm text-red-300">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-slate-300">
              Email
            </label>
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full rounded-xl border border-white/10 bg-navy-950 px-4 py-2.5 text-sm text-white outline-none focus:border-pitch-500"
              placeholder="fan@example.com"
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-slate-300">
              Password
            </label>
            <input
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-xl border border-white/10 bg-navy-950 px-4 py-2.5 text-sm text-white outline-none focus:border-pitch-500"
              placeholder="••••••••"
            />
          </div>
          <div className="text-right">
            <Link to="/forgot-password" className="text-xs font-semibold text-sky-400 hover:underline">
              Forgot password?
            </Link>
          </div>
          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-xl bg-pitch-500 py-2.5 text-sm font-bold text-navy-950 transition hover:bg-pitch-400 disabled:opacity-60"
          >
            {submitting ? 'Signing in...' : 'Sign In'}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-slate-400">
          Don't have an account?{' '}
          <Link to="/signup" className="font-semibold text-pitch-400 hover:underline">
            Sign up
          </Link>
        </p>
        <p className="mt-3 rounded-lg bg-navy-950/70 p-2.5 text-center text-[11px] text-slate-400">
          Admin Login: <span className="text-pitch-400">admin@krikbuzz.local</span> /{' '}
          <span className="text-pitch-400">123456</span>
        </p>
      </div>
    </div>
  )
}
