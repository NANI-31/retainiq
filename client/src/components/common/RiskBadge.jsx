import { Badge } from '@/components/ui/Badge'

const TIER_MAP = {
  critical: { label: 'Critical', tone: 'danger' },
  high: { label: 'High Risk', tone: 'warning' },
  medium: { label: 'Medium', tone: 'teal' },
  low: { label: 'Low Risk', tone: 'success' },
}

export function RiskBadge({ tier }) {
  const cfg = TIER_MAP[tier] || { label: tier || 'Unknown', tone: 'neutral' }
  return <Badge tone={cfg.tone}>{cfg.label}</Badge>
}
