import { useEffect, useState } from 'react'
import { Pause, Play, RefreshCw, Shield, Zap } from 'lucide-react'
import { api } from '../services/api'
import { useAuth } from '../context/AuthContext'
import type { User } from '../types'

interface Overview {
  users_count: number
  matches_count: number
  balls_count: number
  predictions_count: number
  chat_count: number
  connected_fans: number
  simulator_status: string
  server_health: string
}

export function AdminPage() {
  const { user } = useAuth()
  const [overview, setOverview] = useState<Overview | null>(null)
  const [users, setUsers] = useState<User[]>([])
  const [msg, setMsg] = useState('')

  const load = async () => {
    try {
      const [oRes, uRes] = await Promise.all([
        api.get<Overview>('/api/admin/overview'),
        api.get<User[]>('/api/admin/users'),
      ])
      setOverview(oRes.data)
      setUsers(uRes.data)
    } catch {
      setMsg('Admin privileges required.')
    }
  }

  useEffect(() => {
    load()
  }, [])

  const action = async (act: 'start' | 'pause' | 'resume' | 'ball' | 'reset') => {
    if (act === 'reset' && !window.confirm('Reset the demo match and delete all its balls & predictions?')) return
    try {
      await api.post(`/api/admin/simulator/${act}?match_id=demo`)
      setMsg(`Action "${act}" executed successfully.`)
      load()
    } catch {
      setMsg(`Action "${act}" failed.`)
    }
  }

  if (user?.role !== 'admin') {
    return (
      <div className="mx-auto max-w-2xl px-4 py-16 text-center">
        <Shield className="mx-auto h-10 w-10 text-red-400" />
        <h1 className="mt-4 text-2xl font-black text-white">Access Denied</h1>
        <p className="mt-2 text-sm text-slate-400">Admin privileges are required to view this dashboard.</p>
      </div>
    )
  }

  return (
    <div className="mx-auto max-w-7xl px-4 py-8 sm:px-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-black text-white">Admin Control Centre</h1>
          <p className="text-sm text-slate-400">Monitor system health and control the live cricket simulator.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button
            onClick={() => action('start')}
            className="flex items-center gap-1.5 rounded-xl bg-pitch-500 px-3.5 py-2 text-xs font-bold text-navy-950 hover:bg-pitch-400"
          >
            <Play className="h-3.5 w-3.5" /> Start
          </button>
          <button
            onClick={() => action('pause')}
            className="flex items-center gap-1.5 rounded-xl border border-white/10 bg-navy-900 px-3.5 py-2 text-xs font-bold text-white hover:bg-white/10"
          >
            <Pause className="h-3.5 w-3.5" /> Pause
          </button>
          <button
            onClick={() => action('ball')}
            className="flex items-center gap-1.5 rounded-xl bg-sky-500 px-3.5 py-2 text-xs font-bold text-navy-950 hover:bg-sky-400"
          >
            <Zap className="h-3.5 w-3.5" /> Trigger Ball
          </button>
          <button
            onClick={() => action('reset')}
            className="flex items-center gap-1.5 rounded-xl bg-red-500/20 px-3.5 py-2 text-xs font-bold text-red-300 ring-1 ring-red-500/40 hover:bg-red-500/30"
          >
            <RefreshCw className="h-3.5 w-3.5" /> Reset Demo
          </button>
        </div>
      </div>

      {msg && <p className="mt-4 text-xs font-semibold text-pitch-400">{msg}</p>}

      {overview && (
        <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {[
            ['Simulator Status', overview.simulator_status.toUpperCase()],
            ['Connected Fans', overview.connected_fans],
            ['Total Deliveries', overview.balls_count],
            ['Registered Users', overview.users_count],
            ['Active Matches', overview.matches_count],
            ['Predictions', overview.predictions_count],
            ['Chat Messages', overview.chat_count],
            ['Server Health', overview.server_health.toUpperCase()],
          ].map(([label, value]) => (
            <div key={String(label)} className="card-surface p-4">
              <p className="text-xs uppercase tracking-wider text-slate-400">{label}</p>
              <p className="mt-2 text-2xl font-black text-white">{value}</p>
            </div>
          ))}
        </div>
      )}

      <div className="card-surface mt-8 overflow-x-auto p-5">
        <h2 className="mb-3 text-sm font-bold uppercase tracking-wider text-slate-300">Registered Users</h2>
        <table className="w-full text-left text-xs">
          <thead className="border-b border-white/10 text-slate-400">
            <tr>
              <th className="pb-2">Name</th>
              <th className="pb-2">Email</th>
              <th className="pb-2">Role</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {users.map((u) => (
              <tr key={u.id}>
                <td className="py-2 font-semibold text-white">{u.name}</td>
                <td className="py-2 text-slate-300">{u.email}</td>
                <td className="py-2">
                  <span
                    className={`rounded px-2 py-0.5 text-[10px] font-bold uppercase ${
                      u.role === 'admin'
                        ? 'bg-amber-500/20 text-amber-300'
                        : 'bg-pitch-500/15 text-pitch-400'
                    }`}
                  >
                    {u.role}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
