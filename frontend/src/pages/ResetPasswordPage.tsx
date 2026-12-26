import React, { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { api } from '../services/api'

export function ResetPasswordPage() {
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()
  const token = searchParams.get('token') || ''
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setMessage('')
    if (password.length < 6) {
      setError('Password must be at least 6 characters.')
      return
    }
    if (password !== confirm) {
      setError('Passwords do not match.')
      return
    }
    setSubmitting(true)
    try {
      const res = await api.post<{ message: string }>('/api/auth/reset-password', {
        token,
        new_password: password,
      })
      setMessage(res.data.message)
      setTimeout(() => navigate('/login'), 1500)
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setError(msg || 'Invalid or expired reset link.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="mx-auto flex min-h-[calc(100vh-80px)] max-w-md items-center px-4 py-12">
      <div className="card-surface w-full p-8">
        <h1 className="text-2xl font-black text-white">Reset Password</h1>
        <p className="mt-1 text-sm text-slate-400">Choose a new password for your Krikbuzz Live account.</p>

        {error && (
          <div className="mt-4 rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-2.5 text-sm text-red-300">
            {error}
          </div>
        )}
        {message && (
          <div className="mt-4 rounded-xl border border-pitch-500/40 bg-pitch-500/10 px-4 py-2.5 text-sm text-pitch-300">
            {message}
          </div>
        )}

        <form onSubmit={handleSubmit} className="mt-6 space-y-4">
          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-slate-300">
              New Password
            </label>
            <input
              type="password"
              required
              minLength={6}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full rounded-xl border border-white/10 bg-navy-950 px-4 py-2.5 text-sm text-white outline-none focus:border-pitch-500"
              placeholder="At least 6 characters"
            />
          </div>
          <div>
            <label className="mb-1.5 block text-xs font-semibold uppercase tracking-wider text-slate-300">
              Confirm Password
            </label>
            <input
              type="password"
              required
              value={confirm}
              onChange={(e) => setConfirm(e.target.value)}
              className="w-full rounded-xl border border-white/10 bg-navy-950 px-4 py-2.5 text-sm text-white outline-none focus:border-pitch-500"
              placeholder="Repeat new password"
            />
          </div>
          <button
            type="submit"
            disabled={submitting || !token}
            className="w-full rounded-xl bg-pitch-500 py-2.5 text-sm font-bold text-navy-950 transition hover:bg-pitch-400 disabled:opacity-60"
          >
            {submitting ? 'Updating...' : 'Update Password'}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-slate-400">
          <Link to="/login" className="font-semibold text-pitch-400 hover:underline">
            Back to Login
          </Link>
        </p>
      </div>
    </div>
  )
}
