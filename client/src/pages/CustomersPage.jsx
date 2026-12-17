import { RefreshCw, Search, Upload } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { CsvUploadModal } from '@/components/customers/CsvUploadModal'
import { CustomerTable } from '@/components/customers/CustomerTable'
import { BatchJobBanner } from '@/components/predictions/BatchJobBanner'
import { Button } from '@/components/ui/Button'
import { Card } from '@/components/ui/Card'
import { Select } from '@/components/ui/Select'
import { ROLES } from '@/config/constants'
import { useJobPolling } from '@/hooks/useJobPolling'
import { fetchOverviewAnalytics } from '@/store/slices/analyticsSlice'
import { fetchCustomers, setActiveJob } from '@/store/slices/customersSlice'
import { triggerBatchRescore } from '@/store/slices/predictionsSlice'

const RISK_OPTIONS = [
  { value: 'all', label: 'All Risk Tiers' },
  { value: 'critical', label: 'Critical' },
  { value: 'high', label: 'High Risk' },
  { value: 'medium', label: 'Medium' },
  { value: 'low', label: 'Low Risk' },
]

const CONTRACT_OPTIONS = [
  { value: 'all', label: 'All Contracts' },
  { value: 'Month-to-month', label: 'Month-to-month' },
  { value: 'One year', label: 'One year' },
  { value: 'Two year', label: 'Two year' },
]

export default function CustomersPage() {
  const dispatch = useDispatch()
  const { user } = useSelector((state) => state.auth)
  const { items, total, page, pageSize, loading, error } = useSelector((state) => state.customers)
  const [search, setSearch] = useState('')
  const [riskTier, setRiskTier] = useState('all')
  const [contract, setContract] = useState('all')
  const [currentPage, setCurrentPage] = useState(1)
  const [uploadOpen, setUploadOpen] = useState(false)

  const canManageBatch = user?.role === ROLES.ADMIN || user?.role === ROLES.ANALYST

  const loadPage = useCallback(() => {
    const params = {
      page: currentPage,
      page_size: pageSize,
      ...(riskTier !== 'all' ? { risk_tier: riskTier } : {}),
      ...(contract !== 'all' ? { contract } : {}),
      ...(search.trim() ? { search: search.trim() } : {}),
    }
    dispatch(fetchCustomers(params))
  }, [contract, currentPage, dispatch, pageSize, riskTier, search])

  useEffect(() => {
    loadPage()
  }, [loadPage])

  const activeJob = useJobPolling(
    useCallback(() => {
      loadPage()
      dispatch(fetchOverviewAnalytics())
    }, [dispatch, loadPage]),
  )

  const handleBatchRescore = async () => {
    const res = await dispatch(triggerBatchRescore())
    if (triggerBatchRescore.fulfilled.match(res)) {
      dispatch(setActiveJob(res.payload))
    }
  }

  const totalPages = Math.max(Math.ceil(total / pageSize), 1)

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight text-ink">Customer Risk Explorer</h1>
          <p className="mt-1 text-base text-ink-muted">
            {total.toLocaleString()} scored accounts ordered by calibrated churn probability.
          </p>
        </div>

        {canManageBatch ? (
          <div className="flex flex-wrap items-center gap-2.5">
            <Button variant="secondary" onClick={handleBatchRescore}>
              <RefreshCw className="h-4 w-4" />
              <span>Re-score All</span>
            </Button>
            <Button onClick={() => setUploadOpen(true)}>
              <Upload className="h-4 w-4" />
              <span>Import CSV Batch</span>
            </Button>
          </div>
        ) : null}
      </div>

      <BatchJobBanner job={activeJob} />

      <Card className="p-4">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative min-w-[220px] flex-1">
            <Search className="pointer-events-none absolute top-1/2 left-3.5 h-4 w-4 -translate-y-1/2 text-ink-muted" />
            <input
              type="text"
              value={search}
              onChange={(e) => {
                setCurrentPage(1)
                setSearch(e.target.value)
              }}
              placeholder="Search Customer ID (e.g. 7590-VHVEG)..."
              className="h-11 w-full rounded-xl border border-line bg-surface pr-3.5 pl-10 text-base text-ink outline-none focus:border-accent"
            />
          </div>

          <Select
            value={riskTier}
            onValueChange={(val) => {
              setCurrentPage(1)
              setRiskTier(val)
            }}
            options={RISK_OPTIONS}
            className="w-44"
          />

          <Select
            value={contract}
            onValueChange={(val) => {
              setCurrentPage(1)
              setContract(val)
            }}
            options={CONTRACT_OPTIONS}
            className="w-48"
          />
        </div>
      </Card>

      {error ? (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-danger">
          {error}
        </div>
      ) : null}

      <CustomerTable items={items} loading={loading} />

      <div className="flex items-center justify-between text-base text-ink-muted">
        <span>
          Page <strong className="font-mono text-ink">{page}</strong> of{' '}
          <strong className="font-mono text-ink">{totalPages}</strong>
        </span>
        <div className="flex items-center gap-2">
          <Button
            variant="secondary"
            size="sm"
            disabled={page <= 1}
            onClick={() => setCurrentPage((p) => Math.max(p - 1, 1))}
          >
            Previous
          </Button>
          <Button
            variant="secondary"
            size="sm"
            disabled={page >= totalPages}
            onClick={() => setCurrentPage((p) => Math.min(p + 1, totalPages))}
          >
            Next
          </Button>
        </div>
      </div>

      <CsvUploadModal open={uploadOpen} onOpenChange={setUploadOpen} />
    </div>
  )
}
