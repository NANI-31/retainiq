import { cn } from '@/lib/cn'

export function Card({ className, children, ...props }) {
  return (
    <div
      className={cn(
        'rounded-2xl border border-line bg-surface p-6 shadow-[0_1px_3px_rgba(17,24,28,0.04)]',
        className,
      )}
      {...props}
    >
      {children}
    </div>
  )
}

export function CardHeader({ className, children }) {
  return <div className={cn('mb-4 flex flex-wrap items-center justify-between gap-3', className)}>{children}</div>
}

export function CardTitle({ className, children }) {
  return <h2 className={cn('text-lg font-bold tracking-tight text-ink', className)}>{children}</h2>
}
