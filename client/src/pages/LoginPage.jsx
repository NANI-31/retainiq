import { Activity, ArrowRight, ShieldCheck } from 'lucide-react'
import { useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { Link, Navigate } from 'react-router'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { clearAuthError, loginUser } from '@/store/slices/authSlice'

export default function LoginPage() {
  const dispatch = useDispatch()
  const { accessToken, loading, error } = useSelector((state) => state.auth)
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')

  if (accessToken) {
    return <Navigate to="/dashboard" replace />
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    dispatch(clearAuthError())
    await dispatch(loginUser({ email, password }))
  }

  return (
    <div className="relative flex min-h-screen flex-col items-center justify-center bg-canvas px-4 py-12">
      <div className="pointer-events-none absolute inset-x-0 top-0 h-72 bg-gradient-to-b from-teal-50/80 to-transparent" />

      <div className="relative w-full max-w-md">
        <div className="mb-8 flex flex-col items-center text-center">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-accent text-white shadow-sm">
            <Activity className="h-6 w-6" />
          </div>
          <h1 className="mt-4 text-3xl font-extrabold tracking-tight text-ink">
            Sign in to RetainIQ
          </h1>
          <p className="mt-1.5 text-base text-ink-muted">
            Explainable churn scoring, threshold economics, and retention playbooks.
          </p>
        </div>

        <Card className="p-8">
          <form onSubmit={handleSubmit} className="space-y-4">
            {error ? (
              <div className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm font-medium text-danger">
                {error}
              </div>
            ) : null}

            <div>
              <label className="mb-1.5 block text-base font-semibold text-ink">Work Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="analyst@company.com"
                className="h-12 w-full rounded-xl border border-line bg-surface px-3.5 text-base text-ink outline-none transition focus:border-accent"
              />
            </div>

            <div>
              <label className="mb-1.5 block text-base font-semibold text-ink">Password</label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="h-12 w-full rounded-xl border border-line bg-surface px-3.5 text-base text-ink outline-none transition focus:border-accent"
              />
            </div>

            <Button type="submit" size="lg" className="w-full" disabled={loading}>
              <span>{loading ? 'Signing in...' : 'Sign in to workspace'}</span>
              <ArrowRight className="h-4 w-4" />
            </Button>
          </form>

          <div className="mt-6 flex items-center justify-between border-t border-line pt-5 text-base">
            <span className="text-ink-muted">New organization?</span>
            <Link to="/register" className="font-semibold text-accent hover:text-accent-strong">
              Create workspace
            </Link>
          </div>
        </Card>

        <div className="mt-5 flex items-center justify-center gap-2 text-sm font-medium text-ink-muted">
          <ShieldCheck className="h-4 w-4 text-accent" />
          <span>Tenant-isolated Scikit-learn inference · JWT + RBAC protected</span>
        </div>
      </div>
    </div>
  )
}
