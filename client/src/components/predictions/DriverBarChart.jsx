export function DriverBarChart({ drivers }) {
  if (!drivers?.length) {
    return (
      <p className="text-base text-ink-muted">
        No significant deviations from the baseline reference profile.
      </p>
    )
  }

  const maxAbs = Math.max(...drivers.map((d) => Math.abs(d.impact)), 0.05)

  return (
    <div className="space-y-3">
      {drivers.map((driver) => {
        const isRisk = driver.direction === 'increases_risk'
        const widthPct = Math.min(Math.max((Math.abs(driver.impact) / maxAbs) * 100, 8), 100)
        const signedPct = `${driver.impact > 0 ? '+' : ''}${(driver.impact * 100).toFixed(1)}%`

        return (
          <div key={driver.feature} className="space-y-1">
            <div className="flex items-center justify-between gap-2 text-base">
              <div className="flex items-center gap-2">
                <span className="font-semibold text-ink">{driver.feature}</span>
                <span className="rounded-md bg-elevated px-2 py-0.5 font-mono text-sm text-ink-muted">
                  {driver.value}
                </span>
              </div>
              <span
                className={`font-mono text-sm font-bold tabular-nums ${
                  isRisk ? 'text-danger' : 'text-success'
                }`}
              >
                {signedPct}
              </span>
            </div>
            <div className="h-2 w-full overflow-hidden rounded-full bg-elevated">
              <div
                className={`h-full rounded-full transition-all ${
                  isRisk ? 'bg-danger' : 'bg-accent'
                }`}
                style={{ width: `${widthPct}%` }}
              />
            </div>
          </div>
        )
      })}
    </div>
  )
}
