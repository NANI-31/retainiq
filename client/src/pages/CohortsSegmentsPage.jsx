import { ArrowRight, Layers } from 'lucide-react'
import { useEffect } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { Link } from 'react-router'
import { Badge } from '@/components/ui/Badge'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { fetchCohortsAndSegments } from '@/store/slices/analyticsSlice'
import { formatINR } from '@/lib/formatCurrency'

const TENURE_BUCKETS = ['0-6m', '7-12m', '13-24m', '25-48m', '49m+']
const CONTRACTS = ['Month-to-month', 'One year', 'Two year']

function cellTone(retentionRate, count) {
  if (!count) return 'bg-elevated/50 text-ink-muted border-line'
  if (retentionRate >= 85) return 'bg-teal-50 text-teal-900 border-teal-200'
  if (retentionRate >= 65) return 'bg-emerald-50 text-emerald-900 border-emerald-200'
  if (retentionRate >= 45) return 'bg-amber-50 text-amber-900 border-amber-200'
  return 'bg-rose-50 text-rose-900 border-rose-200'
}

export default function CohortsSegmentsPage() {
  const dispatch = useDispatch()
  const { cohorts, segments } = useSelector((state) => state.analytics)

  useEffect(() => {
    dispatch(fetchCohortsAndSegments())
  }, [dispatch])

  const cellMap = new Map(
    cohorts.map((c) => [`${c.tenure_bucket}::${c.contract}`, c]),
  )

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight text-ink">
            Cohorts &amp; Behavioral Segments
          </h1>
          <p className="mt-1 text-base text-ink-muted">
            Identify where churn concentrates across tenure milestones, contract terms, and service bundles.
          </p>
        </div>
        <Badge tone="teal">
          <Layers className="h-3.5 w-3.5" />
          <span>5 × 3 Retention Matrix</span>
        </Badge>
      </div>

      <Card>
        <CardHeader>
          <div>
            <CardTitle>Tenure × Contract Retention Heatmap</CardTitle>
            <p className="mt-1 text-base text-ink-muted">
              Expected retention rate (`1 − avg churn probability`), account count, and revenue at risk per cohort.
            </p>
          </div>
        </CardHeader>

        <div className="overflow-x-auto">
          <table className="w-full border-separate border-spacing-2 text-left text-base">
            <thead>
              <tr className="text-sm font-semibold uppercase tracking-wide text-ink-muted">
                <th className="px-2 py-2">Tenure Cohort</th>
                {CONTRACTS.map((contract) => (
                  <th key={contract} className="px-2 py-2">
                    {contract}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {TENURE_BUCKETS.map((bucket) => (
                <tr key={bucket}>
                  <td className="px-2 py-2 font-mono text-base font-bold text-ink">{bucket}</td>
                  {CONTRACTS.map((contract) => {
                    const cell = cellMap.get(`${bucket}::${contract}`)
                    const count = cell?.customer_count ?? 0
                    const retention = cell?.retention_rate ?? 100
                    const revRisk = cell?.revenue_at_risk ?? 0

                    return (
                      <td key={contract} className="w-1/3">
                        <div
                          className={`rounded-xl border p-3.5 transition ${cellTone(retention, count)}`}
                        >
                          <div className="flex items-baseline justify-between">
                            <span className="font-mono text-xl font-extrabold tabular-nums">
                              {count ? `${retention.toFixed(1)}%` : '—'}
                            </span>
                            <span className="font-mono text-sm font-semibold">
                              {count} accts
                            </span>
                          </div>
                          <div className="mt-1 text-sm opacity-85">
                            {count
                              ? `At risk: ${formatINR(revRisk)}`
                              : 'No accounts in cohort'}
                          </div>
                        </div>
                      </td>
                    )
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <div>
        <h2 className="mb-3 text-xl font-bold tracking-tight text-ink">
          Actionable Retention Segments
        </h2>
        <div className="grid gap-4 md:grid-cols-2">
          {segments.map((seg) => (
            <Card key={seg.name} className="flex flex-col justify-between p-5">
              <div>
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h3 className="text-lg font-bold text-ink">{seg.name}</h3>
                    <p className="mt-1 text-base text-ink-muted">{seg.description}</p>
                  </div>
                  <Badge tone={seg.avg_churn_prob >= 0.45 ? 'danger' : seg.avg_churn_prob >= 0.25 ? 'warning' : 'success'}>
                    {(seg.avg_churn_prob * 100).toFixed(1)}% avg risk
                  </Badge>
                </div>

                <div className="mt-4 grid grid-cols-3 gap-3 rounded-xl bg-elevated/60 p-3.5 text-base">
                  <div>
                    <span className="text-sm text-ink-muted">Accounts</span>
                    <div className="font-mono font-bold text-ink">{seg.customer_count}</div>
                  </div>
                  <div>
                    <span className="text-sm text-ink-muted">Org Share</span>
                    <div className="font-mono font-bold text-ink">{seg.share_pct}%</div>
                  </div>
                  <div>
                    <span className="text-sm text-ink-muted">Rev at Risk</span>
                    <div className="font-mono font-bold text-danger">
                      {formatINR(seg.total_revenue_at_risk)}
                    </div>
                  </div>
                </div>
              </div>

              <div className="mt-4 flex justify-end">
                <Link
                  to="/campaigns"
                  className="inline-flex items-center gap-1.5 text-base font-semibold text-accent hover:text-accent-strong"
                >
                  <span>Target with campaign</span>
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </div>
            </Card>
          ))}
        </div>
      </div>
    </div>
  )
}
