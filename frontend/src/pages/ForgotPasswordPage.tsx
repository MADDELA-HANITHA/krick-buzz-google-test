import React, { useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../services/api'

export function ForgotPasswordPage() {
  const [email, setEmail] = useState('')
  const [message, setMessage] = useState('')
  const [devLink, setDevLink] = useState('')
  const [error, setError] = useState('')
  const [submitting, setSubmitting] = useState(false)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    setMessage('')
    setDevLink('')
    setSubmitting(true)
    try {
      const res = await api.post<{ message: string; dev_reset_link?: string }>('/api/auth/forgot-password', { email })
      setMessage(res.data.message)
      if (res.data.dev_reset_link) setDevLink(res.data.dev_reset_link)
    } catch (err: unknown) {
      const msg = (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail
      setError(msg || 'Could not process password reset request.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="mx-auto flex min-h-[calc(100vh-80px)] max-w-md items-center px-4 py-12">
      <div className="card-surface w-full p-8">
        <h1 className="text-2xl font-black text-white">Forgot Password</h1>
        <p className="mt-1 text-sm text-slate-400">
          Enter your registered email and we will send you a password reset link.
        </p>

        {error && (
          <div className="mt-4 rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-2.5 text-sm text-red-300">
            {error}
          </div>
        )}
        {message && (
          <div className="mt-4 rounded-xl border border-pitch-500/40 bg-pitch-500/10 px-4 py-2.5 text-sm text-pitch-300">
            {message}
            {devLink && (
              <div className="mt-2">
                <a href={devLink} className="break-all font-bold text-sky-400 underline">
                  Open Reset Password Link →
                </a>
              </div>
            )}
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
              placeholder="you@example.com"
            />
          </div>
          <button
            type="submit"
            disabled={submitting}
            className="w-full rounded-xl bg-pitch-500 py-2.5 text-sm font-bold text-navy-950 transition hover:bg-pitch-400 disabled:opacity-60"
          >
            {submitting ? 'Sending link...' : 'Send Reset Link'}
          </button>
        </form>

        <p className="mt-6 text-center text-sm text-slate-400">
          Remembered your password?{' '}
          <Link to="/login" className="font-semibold text-pitch-400 hover:underline">
            Back to Login
          </Link>
        </p>
      </div>
    </div>
  )
}
