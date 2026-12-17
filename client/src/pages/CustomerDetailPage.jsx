import { ArrowLeft, CheckCircle2, Loader2 } from 'lucide-react'
import { useEffect } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { Link, useParams } from 'react-router'
import { DriverBarChart } from '@/components/predictions/DriverBarChart'
import { RiskScoreGauge } from '@/components/predictions/RiskScoreGauge'
import { WhatIfSimulator } from '@/components/predictions/WhatIfSimulator'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { clearCustomerDetail, fetchCustomerDetail } from '@/store/slices/customersSlice'
import { formatINR } from '@/lib/formatCurrency'

export default function CustomerDetailPage() {
  const { customerId } = useParams()
  const dispatch = useDispatch()
  const { currentDetail, detailLoading, error } = useSelector((state) => state.customers)

  useEffect(() => {
    if (customerId) {
      dispatch(fetchCustomerDetail(customerId))
    }
    return () => {
      dispatch(clearCustomerDetail())
    }
  }, [customerId, dispatch])

  if (detailLoading || !currentDetail) {
    return (
      <div className="flex min-h-[45vh] items-center justify-center text-ink-muted">
        {error ? (
          <div className="rounded-xl border border-rose-200 bg-rose-50 px-5 py-4 text-sm text-danger">
            {error}
          </div>
        ) : (
          <Loader2 className="h-6 w-6 animate-spin text-accent" />
        )}
      </div>
    )
  }

  const { customer, prediction } = currentDetail

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <Link
            to="/customers"
            className="inline-flex items-center gap-1.5 text-base font-semibold text-ink-muted hover:text-accent"
          >
            <ArrowLeft className="h-4 w-4" />
            <span>Back to Customer Explorer</span>
          </Link>
          <h1 className="mt-2 font-mono text-3xl font-extrabold tracking-tight text-ink">
            {customer.external_customer_id}
          </h1>
          <p className="mt-0.5 text-base text-ink-muted">
            {customer.contract} · {customer.services?.internet_service} · {customer.tenure_months} months
            tenure · {formatINR(customer.monthly_charges, 2)}/mo · Est. LTV{' '}
            {formatINR(customer.estimated_ltv)}
          </p>
        </div>

        <div className="rounded-2xl border border-line bg-surface px-5 py-3.5 text-right">
          <span className="text-sm font-semibold uppercase tracking-wide text-ink-muted">
            Revenue at Risk
          </span>
          <div className="font-mono text-2xl font-extrabold tabular-nums text-danger">
            {formatINR(prediction.revenue_at_risk)}
          </div>
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="space-y-6 lg:col-span-6">
          <Card>
            <CardHeader>
              <CardTitle>Calibrated Risk Assessment</CardTitle>
            </CardHeader>
            <RiskScoreGauge
              probability={prediction.churn_probability}
              threshold={prediction.threshold_used}
              riskTier={prediction.risk_tier}
            />
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Customer-Level Churn Drivers</CardTitle>
              <span className="text-sm text-ink-muted">Perturbation vs baseline</span>
            </CardHeader>
            <DriverBarChart drivers={prediction.top_drivers} />
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Recommended Retention Playbook</CardTitle>
            </CardHeader>
            <ul className="space-y-3">
              {prediction.recommended_actions.map((action) => (
                <li key={action} className="flex items-start gap-2.5 text-base text-ink">
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-accent" />
                  <span>{action}</span>
                </li>
              ))}
            </ul>
          </Card>
        </div>

        <div className="lg:col-span-6">
          <WhatIfSimulator key={customer.id} customer={customer} />
        </div>
      </div>
    </div>
  )
}
