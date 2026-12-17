import { cn } from '@/lib/cn'

const VARIANTS = {
  primary: 'bg-accent text-white hover:bg-accent-strong shadow-xs border border-transparent',
  secondary: 'bg-surface text-ink border border-line hover:bg-elevated',
  ghost: 'bg-transparent text-ink-muted hover:bg-elevated hover:text-ink border border-transparent',
  danger: 'bg-danger text-white hover:bg-red-700 border border-transparent',
}

const SIZES = {
  sm: 'h-9 px-3.5 text-sm rounded-lg',
  md: 'h-11 px-4 text-base rounded-xl',
  lg: 'h-12 px-5 text-base rounded-xl',
}

export function Button({
  variant = 'primary',
  size = 'md',
  className,
  type = 'button',
  children,
  ...props
}) {
  return (
    <button
      type={type}
      className={cn(
        'inline-flex cursor-pointer items-center justify-center gap-2 font-semibold transition disabled:cursor-not-allowed disabled:opacity-50',
        VARIANTS[variant] || VARIANTS.primary,
        SIZES[size] || SIZES.md,
        className,
      )}
      {...props}
    >
      {children}
    </button>
  )
}
