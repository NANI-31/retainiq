import {
  Activity,
  BarChart3,
  Building2,
  Layers,
  LogOut,
  Megaphone,
  Menu,
  SlidersHorizontal,
  Users,
  X,
} from 'lucide-react'
import { useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { NavLink, useNavigate } from 'react-router'
import { WarmupBanner } from '@/components/common/WarmupBanner'
import { Badge } from '@/components/ui/Badge'
import { cn } from '@/lib/cn'
import { logoutUser } from '@/store/slices/authSlice'

const NAV_ITEMS = [
  { to: '/dashboard', label: 'Overview', icon: BarChart3 },
  { to: '/customers', label: 'Customers', icon: Users },
  { to: '/cohorts', label: 'Cohorts', icon: Layers },
  { to: '/models', label: 'Models', icon: SlidersHorizontal },
  { to: '/campaigns', label: 'Campaigns', icon: Megaphone },
]

export function AppShell({ children }) {
  const dispatch = useDispatch()
  const navigate = useNavigate()
  const { user, organization } = useSelector((state) => state.auth)
  const [mobileOpen, setMobileOpen] = useState(false)

  const handleLogout = async () => {
    await dispatch(logoutUser())
    navigate('/login', { replace: true })
  }

  return (
    <div className="flex h-screen flex-col overflow-hidden bg-canvas text-ink">
      <header className="shrink-0 border-b border-line bg-surface">
        <div className="mx-auto flex h-14 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
          <div className="flex min-w-0 items-center gap-6">
            <NavLink to="/dashboard" className="flex shrink-0 items-center gap-2.5 whitespace-nowrap">
              <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-accent text-white">
                <Activity className="h-4 w-4" />
              </div>
              <span className="text-lg font-extrabold tracking-tight text-ink">RetainIQ</span>
            </NavLink>

            {organization ? (
              <div className="hidden shrink-0 items-center gap-1.5 border-l border-line pl-4 text-sm font-semibold whitespace-nowrap text-ink-muted xl:inline-flex">
                <Building2 className="h-4 w-4 text-accent" />
                <span className="max-w-[140px] truncate">{organization.name}</span>
              </div>
            ) : null}

            <nav className="hidden items-center gap-1 lg:flex">
              {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  className={({ isActive }) =>
                    cn(
                      'inline-flex h-14 shrink-0 items-center gap-2 border-b-2 px-3 text-[15px] font-semibold whitespace-nowrap transition',
                      isActive
                        ? 'border-accent text-accent'
                        : 'border-transparent text-ink-muted hover:text-ink',
                    )
                  }
                >
                  <Icon className="h-4 w-4 shrink-0" />
                  <span>{label}</span>
                </NavLink>
              ))}
            </nav>
          </div>

          <div className="hidden shrink-0 items-center gap-2.5 lg:flex">
            {user ? (
              <div className="flex items-center gap-2 rounded-lg border border-line bg-canvas px-3 py-1 whitespace-nowrap">
                <span className="max-w-[140px] truncate text-sm font-semibold text-ink">
                  {user.name}
                </span>
                <Badge tone="teal" className="px-2 py-0.5 text-xs uppercase">
                  {user.role}
                </Badge>
              </div>
            ) : null}

            <button
              type="button"
              onClick={handleLogout}
              className="inline-flex h-9 shrink-0 cursor-pointer items-center gap-1.5 rounded-lg border border-line bg-surface px-3 text-sm font-semibold whitespace-nowrap text-ink-muted transition hover:border-danger/40 hover:bg-rose-50 hover:text-danger"
            >
              <LogOut className="h-3.5 w-3.5 shrink-0" />
              <span>Sign out</span>
            </button>
          </div>

          <button
            type="button"
            onClick={() => setMobileOpen((v) => !v)}
            className="inline-flex cursor-pointer items-center justify-center rounded-lg border border-line p-2 text-ink lg:hidden"
            aria-label="Toggle navigation"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>

        {mobileOpen ? (
          <div className="border-t border-line bg-surface px-4 py-3 lg:hidden">
            <nav className="flex flex-col gap-1">
              {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
                <NavLink
                  key={to}
                  to={to}
                  onClick={() => setMobileOpen(false)}
                  className={({ isActive }) =>
                    cn(
                      'flex items-center gap-2.5 rounded-xl px-3 py-2.5 text-base font-semibold',
                      isActive ? 'bg-teal-50 text-accent' : 'text-ink-muted hover:bg-elevated',
                    )
                  }
                >
                  <Icon className="h-4 w-4" />
                  <span>{label}</span>
                </NavLink>
              ))}
            </nav>
            <div className="mt-3 flex items-center justify-between border-t border-line pt-3">
              <div className="flex items-center gap-2 text-base font-semibold text-ink">
                <span>{user?.name}</span>
                {organization ? (
                  <span className="text-sm font-normal text-ink-muted">· {organization.name}</span>
                ) : null}
              </div>
              <button
                type="button"
                onClick={handleLogout}
                className="inline-flex cursor-pointer items-center gap-1.5 text-base font-semibold text-danger"
              >
                <LogOut className="h-4 w-4" />
                <span>Sign out</span>
              </button>
            </div>
          </div>
        ) : null}
      </header>

      <WarmupBanner />

      <div className="stable-scrollbar flex-1 overflow-y-auto overflow-x-hidden">
        <main className="mx-auto w-full max-w-7xl px-4 py-7 sm:px-6 lg:px-8">{children}</main>
      </div>
    </div>
  )
}
