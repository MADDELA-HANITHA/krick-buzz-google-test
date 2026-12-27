
import axios from 'axios'

const API_BASE = import.meta.env.PROD
  ? 'https://krick-buzz-google-test.onrender.com'
  : ''

export const api = axios.create({
  baseURL: API_BASE,
  timeout: 60000,
  headers: { 'Content-Type': 'application/json' },
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('krikbuzz_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

export function getWsUrl(matchId: string, since: number): string {
  const envWs = import.meta.env.VITE_WS_URL
  const wsBase = import.meta.env.PROD
    ? 'wss://krick-buzz-google-test.onrender.com'
    : envWs || `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}`

  return `${wsBase.replace(/\/$/, '')}/ws?matchId=${encodeURIComponent(matchId)}&since=${since}`
}
