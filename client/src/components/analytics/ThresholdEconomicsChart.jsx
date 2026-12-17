export function ThresholdEconomicsChart({ curve, optimalThreshold }) {
  if (!curve?.length) {
    return (
      <div className="rounded-xl border border-line bg-elevated/40 p-8 text-center text-sm text-ink-muted">
        No threshold curve data available.
      </div>
    )
  }

  const width = 680
  const height = 240
  const padL = 56
  const padR = 20
  const padT = 20
  const padB = 34
  const plotW = width - padL - padR
  const plotH = height - padT - padB

  const savingsVals = curve.map((p) => p.expected_net_savings)
  const minVal = Math.min(...savingsVals, 0)
  const maxVal = Math.max(...savingsVals, 100)
  const span = Math.max(maxVal - minVal, 1)

  const xFor = (idx) => padL + (idx / Math.max(curve.length - 1, 1)) * plotW
  const yFor = (val) => padT + ((maxVal - val) / span) * plotH

  const linePoints = curve.map((p, i) => `${xFor(i)},${yFor(p.expected_net_savings)}`).join(' ')
  const optIndex = curve.findIndex((p) => Math.abs(p.threshold - optimalThreshold) < 0.001)
  const zeroY = yFor(0)

  return (
    <div className="w-full overflow-x-auto">
      <svg viewBox={`0 0 ${width} ${height}`} className="h-60 w-full min-w-[520px]">
        <line x1={padL} y1={zeroY} x2={width - padR} y2={zeroY} stroke="#d6d3cb" strokeDasharray="4 4" />
        <line x1={padL} y1={padT} x2={padL} y2={height - padB} stroke="#e6e3dc" />

        {optIndex >= 0 ? (
          <line
            x1={xFor(optIndex)}
            y1={padT}
            x2={xFor(optIndex)}
            y2={height - padB}
            stroke="#dc2626"
            strokeWidth="1.5"
            strokeDasharray="4 3"
          />
        ) : null}

        <polyline
          fill="none"
          stroke="#0d9488"
          strokeWidth="2.75"
          strokeLinecap="round"
          strokeLinejoin="round"
          points={linePoints}
        />

        {curve.map((p, idx) => {
          const isOpt = idx === optIndex
          return (
            <g key={p.threshold}>
              <circle
                cx={xFor(idx)}
                cy={yFor(p.expected_net_savings)}
                r={isOpt ? 5.5 : 3.2}
                fill={isOpt ? '#dc2626' : '#0d9488'}
                stroke="#ffffff"
                strokeWidth="1.5"
              />
              {idx % 2 === 0 ? (
                <text
                  x={xFor(idx)}
                  y={height - 10}
                  textAnchor="middle"
                  className="fill-ink-muted font-mono text-xs"
                >
                  {p.threshold.toFixed(2)}
                </text>
              ) : null}
            </g>
          )
        })}

        <text x={padL - 8} y={padT + 8} textAnchor="end" className="fill-ink-muted font-mono text-[10px]">
          ₹{Math.round(maxVal / 1000)}k
        </text>
        <text x={padL - 8} y={zeroY + 4} textAnchor="end" className="fill-ink-muted font-mono text-[10px]">
          ₹0
        </text>
      </svg>
    </div>
  )
}
