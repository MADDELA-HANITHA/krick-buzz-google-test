import React from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider, useAuth } from './context/AuthContext'
import { Navbar } from './components/Navbar'
import { LoginPage } from './pages/LoginPage'
import { SignupPage } from './pages/SignupPage'
import { ForgotPasswordPage } from './pages/ForgotPasswordPage'
import { ResetPasswordPage } from './pages/ResetPasswordPage'
import { HomeDirectoryPage } from './pages/HomeDirectoryPage'
import { DashboardPage } from './pages/DashboardPage'
import { AdminPage } from './pages/AdminPage'

function ProtectedRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth()
  if (loading) {
    return (
      <div className="flex min-h-[60vh] items-center justify-center text-sm text-slate-400">
        Checking session...
      </div>
    )
  }
  if (!user) {
    return <Navigate to="/login" replace />
  }
  return <>{children}</>
}

export function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <div className="min-h-screen text-white">
          <Navbar />
          <Routes>
            <Route path="/login" element={<LoginPage />} />
            <Route path="/signup" element={<SignupPage />} />
            <Route path="/forgot-password" element={<ForgotPasswordPage />} />
            <Route path="/reset-password" element={<ResetPasswordPage />} />
            <Route path="/" element={<ProtectedRoute><HomeDirectoryPage initialStatus="all" /></ProtectedRoute>} />
            <Route path="/matches/live" element={<ProtectedRoute><HomeDirectoryPage initialStatus="live" /></ProtectedRoute>} />
            <Route path="/matches/upcoming" element={<ProtectedRoute><HomeDirectoryPage initialStatus="upcoming" /></ProtectedRoute>} />
            <Route path="/matches/completed" element={<ProtectedRoute><HomeDirectoryPage initialStatus="completed" /></ProtectedRoute>} />
            <Route path="/match/:id" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
            <Route path="/match/:id/:tab" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
            <Route path="/leaderboard" element={<ProtectedRoute><DashboardPage /></ProtectedRoute>} />
            <Route path="/dashboard" element={<ProtectedRoute><HomeDirectoryPage initialStatus="all" /></ProtectedRoute>} />
            <Route path="/admin" element={<ProtectedRoute><AdminPage /></ProtectedRoute>} />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </div>
      </BrowserRouter>
    </AuthProvider>
  )
}

export default App
