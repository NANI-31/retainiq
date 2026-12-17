import { AlertTriangle, ArrowRight, IndianRupee, Megaphone, Users } from 'lucide-react'
import { useEffect } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { Link } from 'react-router'
import { RiskBadge } from '@/components/common/RiskBadge'
import { Badge } from '@/components/ui/Badge'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { formatINR } from '@/lib/formatCurrency'
import { fetchOverviewAnalytics } from '@/store/slices/analyticsSlice'
import { fetchCustomers } from '@/store/slices/customersSlice'

export default function DashboardPage() {
  const dispatch = useDispatch()
  const { overview, loading } = useSelector((state) => state.analytics)
  const { items: topRiskCustomers } = useSelector((state) => state.customers)

  useEffect(() => {
    dispatch(fetchOverviewAnalytics())
    dispatch(fetchCustomers({ page: 1, page_size: 6 }))
  }, [dispatch])

  const tierCounts = overview?.risk_tier_counts || { critical: 0, high: 0, medium: 0, low: 0 }
  const total = Math.max(overview?.total_customers || 0, 1)

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight text-ink">
            Retention Intelligence Overview
          </h1>
          <p className="mt-1 text-base text-ink-muted">
            Calibrated churn risk, revenue exposure, and active retention interventions.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Badge tone="teal">
            Model: {overview?.active_model_version || 'retainiq_baseline_v1'}
          </Badge>
          <Badge tone="neutral">
            Threshold: {((overview?.decision_threshold ?? 0.35) * 100).toFixed(0)}%
          </Badge>
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="p-5">
          <div className="flex items-center justify-between text-ink-muted">
            <span className="text-sm font-semibold uppercase tracking-wide">Total Customers</span>
            <Users className="h-4 w-4 text-accent" />
          </div>
          <div className="mt-3 font-mono text-3xl font-extrabold tabular-nums text-ink">
            {loading && !overview ? '—' : (overview?.total_customers ?? 0).toLocaleString()}
          </div>
          <p className="mt-1 text-sm text-ink-muted">
            Avg churn probability:{' '}
            <span className="font-mono font-semibold text-ink">
              {((overview?.avg_churn_probability ?? 0) * 100).toFixed(1)}%
            </span>
          </p>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between text-ink-muted">
            <span className="text-sm font-semibold uppercase tracking-wide">Critical &amp; High Risk</span>
            <AlertTriangle className="h-4 w-4 text-warning" />
          </div>
          <div className="mt-3 font-mono text-3xl font-extrabold tabular-nums text-ink">
            {loading && !overview ? '—' : (overview?.high_critical_count ?? 0).toLocaleString()}
          </div>
          <p className="mt-1 text-sm text-ink-muted">
            Predicted churn rate:{' '}
            <span className="font-mono font-semibold text-danger">
              {(overview?.predicted_churn_rate ?? 0).toFixed(1)}%
            </span>
          </p>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between text-ink-muted">
            <span className="text-sm font-semibold uppercase tracking-wide">Revenue at Risk</span>
            <IndianRupee className="h-4 w-4 text-danger" />
          </div>
          <div className="mt-3 font-mono text-3xl font-extrabold tabular-nums text-ink">
            {loading && !overview ? '—' : formatINR(overview?.revenue_at_risk ?? 0)}
          </div>
          <p className="mt-1 text-sm text-ink-muted">
            Total LTV:{' '}
            <span className="font-mono font-semibold text-ink">
              {formatINR(overview?.total_ltv ?? 0)}
            </span>
          </p>
        </Card>

        <Card className="p-5">
          <div className="flex items-center justify-between text-ink-muted">
            <span className="text-sm font-semibold uppercase tracking-wide">Active Campaigns</span>
            <Megaphone className="h-4 w-4 text-success" />
          </div>
          <div className="mt-3 font-mono text-3xl font-extrabold tabular-nums text-ink">
            {loading && !overview ? '—' : overview?.active_campaigns ?? 0}
          </div>
          <Link
            to="/campaigns"
            className="mt-1 inline-flex items-center gap-1 text-sm font-semibold text-accent hover:text-accent-strong"
          >
            <span>Manage campaigns</span>
            <ArrowRight className="h-3 w-3" />
          </Link>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Risk Tier Distribution</CardTitle>
          <Link
            to="/models"
            className="text-base font-semibold text-accent hover:text-accent-strong"
          >
            Tune cost threshold →
          </Link>
        </CardHeader>

        <div className="flex h-4 w-full overflow-hidden rounded-full bg-elevated">
          <div
            className="bg-danger transition-all"
            style={{ width: `${(tierCounts.critical / total) * 100}%` }}
            title={`Critical: ${tierCounts.critical}`}
          />
          <div
            className="bg-warning transition-all"
            style={{ width: `${(tierCounts.high / total) * 100}%` }}
            title={`High: ${tierCounts.high}`}
          />
          <div
            className="bg-accent transition-all"
            style={{ width: `${(tierCounts.medium / total) * 100}%` }}
            title={`Medium: ${tierCounts.medium}`}
          />
          <div
            className="bg-success transition-all"
            style={{ width: `${(tierCounts.low / total) * 100}%` }}
            title={`Low: ${tierCounts.low}`}
          />
        </div>

        <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
          {[
            { label: 'Critical', count: tierCounts.critical, color: 'bg-danger' },
            { label: 'High Risk', count: tierCounts.high, color: 'bg-warning' },
            { label: 'Medium', count: tierCounts.medium, color: 'bg-accent' },
            { label: 'Low Risk', count: tierCounts.low, color: 'bg-success' },
          ].map((item) => (
            <div key={item.label} className="flex items-center justify-between rounded-xl bg-elevated/60 px-4 py-3 text-base">
              <div className="flex items-center gap-2">
                <span className={`h-2.5 w-2.5 rounded-full ${item.color}`} />
                <span className="font-medium text-ink">{item.label}</span>
              </div>
              <span className="font-mono font-bold tabular-nums text-ink">{item.count}</span>
            </div>
          ))}
        </div>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Highest-Risk Accounts Requiring Intervention</CardTitle>
          <Link
            to="/customers"
            className="inline-flex items-center gap-1 text-base font-semibold text-accent hover:text-accent-strong"
          >
            <span>View all customers</span>
            <ArrowRight className="h-4 w-4" />
          </Link>
        </CardHeader>

        <div className="divide-y divide-line">
          {topRiskCustomers.map((c) => (
            <div key={c.id} className="flex flex-wrap items-center justify-between gap-3 py-3.5">
              <div>
                <div className="flex items-center gap-2.5">
                  <span className="font-mono text-base font-bold text-ink">{c.external_customer_id}</span>
                  <RiskBadge tier={c.latest_risk_tier} />
                </div>
                <p className="mt-0.5 text-sm text-ink-muted">
                  {c.contract} · {c.services?.internet_service} · {c.tenure_months}m tenure ·{' '}
                  {formatINR(c.monthly_charges, 2)}/mo
                </p>
              </div>
              <div className="flex items-center gap-4">
                <span className="font-mono text-base font-bold tabular-nums text-ink">
                  {((c.latest_churn_prob ?? 0) * 100).toFixed(1)}%
                </span>
                <Link
                  to={`/customers/${c.id}`}
                  className="rounded-lg border border-line px-3.5 py-1.5 text-sm font-semibold text-ink hover:border-accent hover:text-accent"
                >
                  Simulate What-If
                </Link>
              </div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  )
}
