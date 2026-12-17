import * as Dialog from '@radix-ui/react-dialog'
import { Megaphone, X } from 'lucide-react'
import { useState } from 'react'
import { useDispatch } from 'react-redux'
import { Button } from '@/components/ui/Button'
import { Select } from '@/components/ui/Select'
import { createCampaign } from '@/store/slices/campaignsSlice'

const SEGMENT_OPTIONS = [
  { value: 'High-Risk Month-to-Month Fiber', label: 'High-Risk Month-to-Month Fiber' },
  { value: 'Early-Tenure Unprotected', label: 'Early-Tenure Unprotected' },
  { value: 'Electronic Check High-Billers', label: 'Electronic Check High-Billers' },
  { value: 'Critical Risk Accounts', label: 'Critical Risk Accounts' },
]

export function CreateCampaignModal({ open, onOpenChange }) {
  const dispatch = useDispatch()
  const [name, setName] = useState('')
  const [targetSegment, setTargetSegment] = useState(SEGMENT_OPTIONS[0].value)
  const [offerType, setOfferType] = useState('1-Year Contract + 10% Loyalty Credit')
  const [costPerUser, setCostPerUser] = useState(400)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    setSubmitting(true)
    setError('')
    const res = await dispatch(
      createCampaign({
        name,
        target_segment: targetSegment,
        offer_type: offerType,
        intervention_cost_per_user: Number(costPerUser),
      }),
    )
    setSubmitting(false)
    if (createCampaign.fulfilled.match(res)) {
      setName('')
      onOpenChange(false)
    } else {
      setError(res.payload || 'Failed to create campaign.')
    }
  }

  return (
    <Dialog.Root open={open} onOpenChange={onOpenChange}>
      <Dialog.Portal>
        <Dialog.Overlay className="fixed inset-0 z-40 bg-ink/40 backdrop-blur-xs" />
        <Dialog.Content className="fixed top-1/2 left-1/2 z-50 w-[92vw] max-w-lg -translate-x-1/2 -translate-y-1/2 rounded-2xl border border-line bg-surface p-6 shadow-xl outline-none">
          <div className="flex items-start justify-between gap-4">
            <div>
              <Dialog.Title className="text-xl font-bold text-ink">
                Launch Retention Campaign
              </Dialog.Title>
              <Dialog.Description className="mt-1 text-base text-ink-muted">
                Targets the top high/critical-risk customers in your organization automatically.
              </Dialog.Description>
            </div>
            <Dialog.Close className="cursor-pointer rounded-lg p-1.5 text-ink-muted hover:bg-elevated hover:text-ink">
              <X className="h-4 w-4" />
            </Dialog.Close>
          </div>

          <form onSubmit={handleSubmit} className="mt-5 space-y-4">
            {error ? (
              <div className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-danger">
                {error}
              </div>
            ) : null}

            <div>
              <label className="mb-1.5 block text-base font-semibold text-ink">Campaign Name</label>
              <input
                type="text"
                required
                minLength={3}
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Q1 Fiber Contract Lock-In"
                className="h-11 w-full rounded-xl border border-line bg-surface px-3.5 text-base text-ink outline-none focus:border-accent"
              />
            </div>

            <div>
              <label className="mb-1.5 block text-base font-semibold text-ink">Target Segment</label>
              <Select
                value={targetSegment}
                onValueChange={setTargetSegment}
                options={SEGMENT_OPTIONS}
                className="w-full"
              />
            </div>

            <div>
              <label className="mb-1.5 block text-base font-semibold text-ink">Retention Offer</label>
              <input
                type="text"
                required
                minLength={3}
                value={offerType}
                onChange={(e) => setOfferType(e.target.value)}
                className="h-11 w-full rounded-xl border border-line bg-surface px-3.5 text-base text-ink outline-none focus:border-accent"
              />
            </div>

            <div>
              <label className="mb-1.5 block text-base font-semibold text-ink">
                Intervention Cost per Customer (₹)
              </label>
              <input
                type="number"
                min={0}
                step={50}
                value={costPerUser}
                onChange={(e) => setCostPerUser(Number(e.target.value))}
                className="h-11 w-full rounded-xl border border-line bg-surface px-3.5 font-mono text-base text-ink outline-none focus:border-accent"
              />
            </div>

            <div className="flex justify-end gap-2.5 pt-2">
              <Button variant="secondary" onClick={() => onOpenChange(false)}>
                Cancel
              </Button>
              <Button type="submit" disabled={submitting}>
                <Megaphone className="h-4 w-4" />
                <span>{submitting ? 'Creating...' : 'Launch Campaign'}</span>
              </Button>
            </div>
          </form>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
