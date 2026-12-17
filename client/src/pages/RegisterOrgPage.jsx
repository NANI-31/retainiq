import { Activity, ArrowRight, Sparkles } from 'lucide-react'
import { useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { Link, Navigate } from 'react-router'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { clearAuthError, registerOrganization } from '@/store/slices/authSlice'

export default function RegisterOrgPage() {
  const dispatch = useDispatch()
  const { accessToken, loading, error } = useSelector((state) => state.auth)
  const [name, setName] = useState('')
  const [organizationName, setOrganizationName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [seedDemo, setSeedDemo] = useState(true)

  if (accessToken) {
    return <Navigate to="/dashboard" replace />
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    dispatch(clearAuthError())
    await dispatch(
      registerOrganization({
        name,
        email,
        password,
        organization_name: organizationName,
        seed_demo: seedDemo,
      }),
    )
  }

  return (
    <div className="relative flex min-h-screen flex-col items-center justify-center bg-canvas px-4 py-12">
      <div className="pointer-events-none absolute inset-x-0 top-0 h-72 bg-gradient-to-b from-teal-50/80 to-transparent" />

      <div className="relative w-full max-w-lg">
        <div className="mb-8 flex flex-col items-center text-center">
          <div className="flex h-12 w-12 items-center justify-center rounded-2xl bg-accent text-white shadow-sm">
            <Activity className="h-6 w-6" />
          </div>
          <h1 className="mt-4 text-3xl font-extrabold tracking-tight text-ink">
            Create RetainIQ Workspace
          </h1>
          <p className="mt-1.5 text-base text-ink-muted">
            Provision a multi-tenant retention workspace with calibrated ML risk scoring.
          </p>
        </div>

        <Card className="p-8">
          <form onSubmit={handleSubmit} className="space-y-4">
            {error ? (
              <div className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm font-medium text-danger">
                {error}
              </div>
            ) : null}

            <div className="grid gap-4 sm:grid-cols-2">
              <div>
                <label className="mb-1.5 block text-base font-semibold text-ink">Your Name</label>
                <input
                  type="text"
                  required
                  minLength={2}
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Alex Rivera"
                  className="h-12 w-full rounded-xl border border-line bg-surface px-3.5 text-base text-ink outline-none transition focus:border-accent"
                />
              </div>

              <div>
                <label className="mb-1.5 block text-base font-semibold text-ink">Organization</label>
                <input
                  type="text"
                  required
                  minLength={2}
                  value={organizationName}
                  onChange={(e) => setOrganizationName(e.target.value)}
                  placeholder="Acme Telecom"
                  className="h-12 w-full rounded-xl border border-line bg-surface px-3.5 text-base text-ink outline-none transition focus:border-accent"
                />
              </div>
            </div>

            <div>
              <label className="mb-1.5 block text-base font-semibold text-ink">Work Email</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="alex@acmetelecom.com"
                className="h-12 w-full rounded-xl border border-line bg-surface px-3.5 text-base text-ink outline-none transition focus:border-accent"
              />
            </div>

            <div>
              <label className="mb-1.5 block text-base font-semibold text-ink">
                Password <span className="font-normal text-ink-muted">(8+ characters)</span>
              </label>
              <input
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Create a strong password"
                className="h-12 w-full rounded-xl border border-line bg-surface px-3.5 text-base text-ink outline-none transition focus:border-accent"
              />
            </div>

            <label className="flex cursor-pointer items-start gap-3 rounded-xl border border-line bg-elevated/50 p-3.5">
              <input
                type="checkbox"
                checked={seedDemo}
                onChange={(e) => setSeedDemo(e.target.checked)}
                className="mt-1 h-4 w-4 accent-teal-600"
              />
              <div className="text-base">
                <div className="flex items-center gap-1.5 font-semibold text-ink">
                  <Sparkles className="h-4 w-4 text-accent" />
                  <span>Seed 150 IBM Telco customers &amp; ML predictions</span>
                </div>
                <p className="mt-0.5 text-sm text-ink-muted">
                  Preloads risk tiers, cohort matrices, and a sample Q4 retention campaign immediately.
                </p>
              </div>
            </label>

            <Button type="submit" size="lg" className="w-full" disabled={loading}>
              <span>{loading ? 'Provisioning workspace...' : 'Create workspace'}</span>
              <ArrowRight className="h-4 w-4" />
            </Button>
          </form>

          <div className="mt-6 flex items-center justify-between border-t border-line pt-5 text-base">
            <span className="text-ink-muted">Already have an account?</span>
            <Link to="/login" className="font-semibold text-accent hover:text-accent-strong">
              Sign in
            </Link>
          </div>
        </Card>
      </div>
    </div>
  )
}
