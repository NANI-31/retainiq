import { CheckCircle2, Plus } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { CreateCampaignModal } from '@/components/campaigns/CreateCampaignModal'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { CAMPAIGN_STATUS, ROLES } from '@/config/constants'
import { fetchCampaigns, updateCampaign } from '@/store/slices/campaignsSlice'
import { formatINR } from '@/lib/formatCurrency'

const STATUS_TONE = {
  active: 'teal',
  completed: 'success',
  draft: 'neutral',
}

export default function CampaignsPage() {
  const dispatch = useDispatch()
  const { user } = useSelector((state) => state.auth)
  const { items, loading, error } = useSelector((state) => state.campaigns)
  const [modalOpen, setModalOpen] = useState(false)

  const canManage = user?.role === ROLES.ADMIN || user?.role === ROLES.ANALYST

  useEffect(() => {
    dispatch(fetchCampaigns())
  }, [dispatch])

  const handleMarkCompleted = (camp) => {
    const defaultSaved = camp.saved_count > 0 ? camp.saved_count : Math.max(Math.round(camp.target_count * 0.35), 1)
    dispatch(
      updateCampaign({
        campaignId: camp.id,
        updates: {
          status: CAMPAIGN_STATUS.COMPLETED,
          saved_count: defaultSaved,
        },
      }),
    )
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight text-ink">
            Retention Campaigns &amp; ROI
          </h1>
          <p className="mt-1 text-base text-ink-muted">
            Track outreach cohorts, saved customer outcomes, and net retention ROI.
          </p>
        </div>

        {canManage ? (
          <Button onClick={() => setModalOpen(true)}>
            <Plus className="h-4 w-4" />
            <span>New Campaign</span>
          </Button>
        ) : null}
      </div>

      {error ? (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-danger">
          {error}
        </div>
      ) : null}

      {loading && !items.length ? (
        <Card className="p-10 text-center text-base text-ink-muted">Loading retention campaigns...</Card>
      ) : !items.length ? (
        <Card className="p-10 text-center text-base text-ink-muted">
          No retention campaigns yet. Launch one to target high-risk segments.
        </Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {items.map((camp) => (
            <Card key={camp.id} className="flex flex-col justify-between p-6">
              <div>
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <h2 className="text-lg font-bold text-ink">{camp.name}</h2>
                    <p className="mt-0.5 text-sm font-medium text-accent">{camp.target_segment}</p>
                  </div>
                  <Badge tone={STATUS_TONE[camp.status] || 'neutral'} className="uppercase">
                    {camp.status}
                  </Badge>
                </div>

                <p className="mt-3 text-base text-ink-muted">{camp.offer_type}</p>

                <div className="mt-4 grid grid-cols-3 gap-3 rounded-xl bg-elevated/60 p-4 text-base">
                  <div>
                    <span className="text-sm text-ink-muted">Targeted</span>
                    <div className="font-mono font-bold text-ink">{camp.target_count}</div>
                  </div>
                  <div>
                    <span className="text-sm text-ink-muted">Saved</span>
                    <div className="font-mono font-bold text-ink">{camp.saved_count}</div>
                  </div>
                  <div>
                    <span className="text-sm text-ink-muted">Est. Net ROI</span>
                    <div
                      className={`font-mono font-bold ${
                        camp.estimated_net_savings >= 0 ? 'text-success' : 'text-danger'
                      }`}
                    >
                      {formatINR(camp.estimated_net_savings)}
                    </div>
                  </div>
                </div>
              </div>

              {canManage && camp.status !== CAMPAIGN_STATUS.COMPLETED ? (
                <div className="mt-4 flex justify-end border-t border-line pt-3">
                  <Button variant="secondary" size="sm" onClick={() => handleMarkCompleted(camp)}>
                    <CheckCircle2 className="h-3.5 w-3.5 text-success" />
                    <span>Complete &amp; Log Saves</span>
                  </Button>
                </div>
              ) : null}
            </Card>
          ))}
        </div>
      )}

      <CreateCampaignModal open={modalOpen} onOpenChange={setModalOpen} />
    </div>
  )
}
