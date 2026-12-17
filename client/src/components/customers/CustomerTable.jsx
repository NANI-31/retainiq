import { ArrowRight } from 'lucide-react'
import { Link } from 'react-router'
import { RiskBadge } from '@/components/common/RiskBadge'
import { formatINR } from '@/lib/formatCurrency'

export function CustomerTable({ items, loading }) {
  if (loading && !items.length) {
    return (
      <div className="rounded-2xl border border-line bg-surface p-10 text-center text-base text-ink-muted">
        Loading customer risk profiles...
      </div>
    )
  }

  if (!items.length) {
    return (
      <div className="rounded-2xl border border-line bg-surface p-10 text-center text-base text-ink-muted">
        No customers matched the current filters.
      </div>
    )
  }

  return (
    <div className="overflow-hidden rounded-2xl border border-line bg-surface shadow-[0_1px_3px_rgba(17,24,28,0.04)]">
      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left text-base">
          <thead>
            <tr className="border-b border-line bg-elevated/60 text-sm font-semibold uppercase tracking-wide text-ink-muted">
              <th className="px-5 py-3.5">Customer ID</th>
              <th className="px-5 py-3.5">Contract &amp; Service</th>
              <th className="px-5 py-3.5 text-right">Tenure</th>
              <th className="px-5 py-3.5 text-right">Monthly</th>
              <th className="px-5 py-3.5 text-right">Est. LTV</th>
              <th className="px-5 py-3.5 text-right">Churn Prob</th>
              <th className="px-5 py-3.5">Risk Tier</th>
              <th className="px-5 py-3.5 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line">
            {items.map((c) => (
              <tr key={c.id} className="transition hover:bg-elevated/40">
                <td className="px-5 py-4 font-mono text-base font-semibold text-ink">
                  {c.external_customer_id}
                </td>
                <td className="px-5 py-4">
                  <div className="font-medium text-ink">{c.contract}</div>
                  <div className="text-sm text-ink-muted">
                    {c.services?.internet_service} · {c.payment_method}
                  </div>
                </td>
                <td className="px-5 py-3.5 text-right font-mono tabular-nums text-ink">
                  {c.tenure_months}m
                </td>
                <td className="px-5 py-3.5 text-right font-mono tabular-nums text-ink">
                  {formatINR(c.monthly_charges, 2)}
                </td>
                <td className="px-5 py-3.5 text-right font-mono tabular-nums text-ink-muted">
                  {formatINR(c.estimated_ltv)}
                </td>
                <td className="px-5 py-3.5 text-right font-mono font-bold tabular-nums text-ink">
                  {c.latest_churn_prob !== null && c.latest_churn_prob !== undefined
                    ? `${(c.latest_churn_prob * 100).toFixed(1)}%`
                    : '—'}
                </td>
                <td className="px-5 py-3.5">
                  <RiskBadge tier={c.latest_risk_tier} />
                </td>
                <td className="px-5 py-3.5 text-right">
                  <Link
                    to={`/customers/${c.id}`}
                    className="inline-flex items-center gap-1 text-base font-semibold text-accent hover:text-accent-strong"
                  >
                    <span>Inspect</span>
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}
