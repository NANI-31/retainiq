import { RiskBadge } from '@/components/common/RiskBadge'

export function RiskScoreGauge({ probability, threshold, riskTier }) {
  const pct = Math.round((probability || 0) * 100)
  const radius = 52
  const circumference = 2 * Math.PI * radius
  const strokeDashoffset = circumference - (Math.min(Math.max(pct, 0), 100) / 100) * circumference

  const strokeColor =
    riskTier === 'critical'
      ? '#dc2626'
      : riskTier === 'high'
        ? '#d97706'
        : riskTier === 'medium'
          ? '#0d9488'
          : '#16a34a'

  return (
    <div className="flex items-center gap-6">
      <div className="relative flex h-32 w-32 shrink-0 items-center justify-center">
        <svg className="h-32 w-32 -rotate-90" viewBox="0 0 128 128">
          <circle cx="64" cy="64" r={radius} stroke="#e6e3dc" strokeWidth="10" fill="none" />
          <circle
            cx="64"
            cy="64"
            r={radius}
            stroke={strokeColor}
            strokeWidth="10"
            strokeLinecap="round"
            fill="none"
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            className="transition-all duration-500"
          />
        </svg>
        <div className="absolute text-center">
          <span className="font-mono text-2xl font-extrabold tabular-nums text-ink">{pct}%</span>
          <span className="block text-xs font-medium text-ink-muted">Churn Risk</span>
        </div>
      </div>

      <div className="space-y-2">
        <RiskBadge tier={riskTier} />
        <p className="text-base text-ink-muted">
          Active threshold:{' '}
          <span className="font-mono font-semibold text-ink">
            {((threshold || 0.35) * 100).toFixed(0)}%
          </span>
        </p>
        <p className="text-sm text-ink-muted">
          Calibrated probability from Scikit-learn pipeline.
        </p>
      </div>
    </div>
  )
}
