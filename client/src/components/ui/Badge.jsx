import { cn } from '@/lib/cn'

const TONES = {
  neutral: 'bg-elevated text-ink-muted border-line',
  teal: 'bg-teal-50 text-teal-800 border-teal-200',
  success: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  warning: 'bg-amber-50 text-amber-800 border-amber-200',
  danger: 'bg-rose-50 text-rose-700 border-rose-200',
}

export function Badge({ tone = 'neutral', className, children }) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full border px-3 py-0.5 text-xs font-semibold',
        TONES[tone] || TONES.neutral,
        className,
      )}
    >
      {children}
    </span>
  )
}
