import { Link } from 'react-router'
import { Button } from '@/components/ui/Button'

export default function NotFoundPage() {
  return (
    <div className="flex min-h-screen flex-col items-center justify-center bg-canvas px-6 text-center">
      <span className="font-mono text-base font-semibold text-accent">404</span>
      <h1 className="mt-2 text-3xl font-extrabold text-ink">Page not found</h1>
      <p className="mt-2 max-w-sm text-base text-ink-muted">
        The requested workspace route does not exist or has moved.
      </p>
      <Link to="/dashboard" className="mt-6">
        <Button>Return to Overview</Button>
      </Link>
    </div>
  )
}
