import { Component } from 'react'
import { Button } from '@/components/ui/Button'

export class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false, message: '' }
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, message: error?.message || 'Unexpected rendering error.' }
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex min-h-screen items-center justify-center bg-canvas px-6">
          <div className="max-w-md rounded-2xl border border-line bg-surface p-8 text-center shadow-sm">
            <h1 className="text-2xl font-bold text-ink">Something went wrong</h1>
            <p className="mt-2 text-base text-ink-muted">{this.state.message}</p>
            <Button className="mt-5" onClick={() => window.location.reload()}>
              Reload Workspace
            </Button>
          </div>
        </div>
      )
    }
    return this.props.children
  }
}
