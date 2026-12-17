import { Badge } from '@/components/ui/Badge'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'

const STATUS_TONE = {
  stable: 'success',
  moderate_shift: 'warning',
  significant_drift: 'danger',
}

export function DriftPanel({ drift }) {
  if (!drift) {
    return null
  }

  const pred = drift.prediction_drift

  return (
    <Card>
      <CardHeader>
        <div>
          <CardTitle>Production Feature &amp; Score Drift (PSI / KS)</CardTitle>
          <p className="mt-1 text-base text-ink-muted">
            Compares live organization accounts ({drift.sample_size} rows) against training baseline.
          </p>
        </div>
        <Badge tone={STATUS_TONE[drift.overall_status] || 'neutral'}>
          {String(drift.overall_status || 'unknown').replace('_', ' ')}
        </Badge>
      </CardHeader>

      {pred ? (
        <div className="mb-5 grid gap-3 rounded-xl border border-line bg-elevated/50 p-4 sm:grid-cols-4">
          <div>
            <span className="text-sm text-ink-muted">Score PSI</span>
            <div className="font-mono text-lg font-bold text-ink">{pred.psi}</div>
          </div>
          <div>
            <span className="text-sm text-ink-muted">KS Statistic</span>
            <div className="font-mono text-lg font-bold text-ink">{pred.ks_statistic}</div>
          </div>
          <div>
            <span className="text-sm text-ink-muted">Baseline Mean Risk</span>
            <div className="font-mono text-lg font-bold text-ink">
              {(pred.reference_mean_prob * 100).toFixed(1)}%
            </div>
          </div>
          <div>
            <span className="text-sm text-ink-muted">Live Mean Risk</span>
            <div className="font-mono text-lg font-bold text-accent">
              {(pred.live_mean_prob * 100).toFixed(1)}%
            </div>
          </div>
        </div>
      ) : null}

      <div className="overflow-x-auto">
        <table className="w-full border-collapse text-left text-base">
          <thead>
            <tr className="border-b border-line text-sm font-semibold uppercase tracking-wide text-ink-muted">
              <th className="py-2.5 pr-4">Feature</th>
              <th className="py-2.5 pr-4">Type</th>
              <th className="py-2.5 pr-4 text-right">PSI</th>
              <th className="py-2.5 pr-4">Reference vs Live</th>
              <th className="py-2.5 text-right">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-line">
            {(drift.features || []).map((f) => (
              <tr key={f.feature}>
                <td className="py-2.5 pr-4 font-mono font-semibold text-ink">{f.feature}</td>
                <td className="py-3 pr-4 text-sm text-ink-muted">{f.kind}</td>
                <td className="py-3 pr-4 text-right font-mono font-bold tabular-nums text-ink">
                  {f.psi.toFixed(4)}
                </td>
                <td className="py-3 pr-4 font-mono text-sm text-ink-muted">
                  {f.kind === 'numeric'
                    ? `${f.reference_mean} → ${f.live_mean}`
                    : `${f.reference_top} → ${f.live_top}`}
                </td>
                <td className="py-2.5 text-right">
                  <Badge tone={STATUS_TONE[f.status] || 'neutral'}>
                    {f.status.replace('_', ' ')}
                  </Badge>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  )
}
