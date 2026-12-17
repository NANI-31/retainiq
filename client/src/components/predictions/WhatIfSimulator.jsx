import { ArrowDownRight, Play, RotateCcw } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { RiskBadge } from '@/components/common/RiskBadge'
import { Button } from '@/components/ui/Button'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { Select } from '@/components/ui/Select'
import { clearWhatIf, runWhatIfSimulation } from '@/store/slices/predictionsSlice'
import { formatINR } from '@/lib/formatCurrency'

const CONTRACT_OPTIONS = [
  { value: 'Month-to-month', label: 'Month-to-month' },
  { value: 'One year', label: 'One year contract' },
  { value: 'Two year', label: 'Two year contract' },
]

const YES_NO_OPTIONS = [
  { value: 'Yes', label: 'Yes (Active)' },
  { value: 'No', label: 'No' },
]

const PAYMENT_OPTIONS = [
  { value: 'Electronic check', label: 'Electronic check' },
  { value: 'Mailed check', label: 'Mailed check' },
  { value: 'Bank transfer (automatic)', label: 'Bank transfer (automatic)' },
  { value: 'Credit card (automatic)', label: 'Credit card (automatic)' },
]

export function WhatIfSimulator({ customer }) {
  const dispatch = useDispatch()
  const { whatIfResult, whatIfLoading, error } = useSelector((state) => state.predictions)

  const [contract, setContract] = useState(customer.contract)
  const [techSupport, setTechSupport] = useState(customer.services?.tech_support || 'No')
  const [onlineSecurity, setOnlineSecurity] = useState(customer.services?.online_security || 'No')
  const [paymentMethod, setPaymentMethod] = useState(customer.payment_method)
  const [monthlyCharges, setMonthlyCharges] = useState(customer.monthly_charges)

  useEffect(() => {
    dispatch(clearWhatIf())
  }, [customer.id, dispatch])

  const handleSimulate = () => {
    dispatch(
      runWhatIfSimulation({
        customerId: customer.id,
        overrides: {
          contract,
          tech_support: techSupport,
          online_security: onlineSecurity,
          payment_method: paymentMethod,
          monthly_charges: Number(monthlyCharges),
        },
      }),
    )
  }

  const handleReset = () => {
    setContract(customer.contract)
    setTechSupport(customer.services?.tech_support || 'No')
    setOnlineSecurity(customer.services?.online_security || 'No')
    setPaymentMethod(customer.payment_method)
    setMonthlyCharges(customer.monthly_charges)
    dispatch(clearWhatIf())
  }

  return (
    <Card>
      <CardHeader>
        <div>
          <CardTitle>What-If Intervention Simulator</CardTitle>
          <p className="mt-1 text-base text-ink-muted">
            Test counterfactual retention offers and re-score with the live ML pipeline.
          </p>
        </div>
        <button
          type="button"
          onClick={handleReset}
          className="inline-flex cursor-pointer items-center gap-1.5 text-sm font-semibold text-ink-muted hover:text-ink"
        >
          <RotateCcw className="h-3.5 w-3.5" />
          <span>Reset</span>
        </button>
      </CardHeader>

      <div className="space-y-4">
        <div className="grid gap-4 sm:grid-cols-2">
          <div>
            <label className="mb-1.5 block text-sm font-semibold uppercase tracking-wide text-ink-muted">
              Contract Term
            </label>
            <Select
              value={contract}
              onValueChange={setContract}
              options={CONTRACT_OPTIONS}
              className="w-full"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-sm font-semibold uppercase tracking-wide text-ink-muted">
              Payment Method
            </label>
            <Select
              value={paymentMethod}
              onValueChange={setPaymentMethod}
              options={PAYMENT_OPTIONS}
              className="w-full"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-sm font-semibold uppercase tracking-wide text-ink-muted">
              Tech Support Bundle
            </label>
            <Select
              value={techSupport}
              onValueChange={setTechSupport}
              options={YES_NO_OPTIONS}
              className="w-full"
            />
          </div>

          <div>
            <label className="mb-1.5 block text-sm font-semibold uppercase tracking-wide text-ink-muted">
              Online Security
            </label>
            <Select
              value={onlineSecurity}
              onValueChange={setOnlineSecurity}
              options={YES_NO_OPTIONS}
              className="w-full"
            />
          </div>
        </div>

        <div>
          <div className="mb-1.5 flex items-center justify-between text-sm font-semibold uppercase tracking-wide text-ink-muted">
            <span>Monthly Charges (Promo Rate)</span>
            <span className="font-mono text-base text-ink">{formatINR(monthlyCharges, 2)}/mo</span>
          </div>
          <input
            type="range"
            min={Math.max(180, Math.round(customer.monthly_charges * 0.6))}
            max={Math.round(customer.monthly_charges * 1.15)}
            step={10}
            value={monthlyCharges}
            onChange={(e) => setMonthlyCharges(Number(e.target.value))}
            className="w-full accent-teal-600"
          />
        </div>

        <Button onClick={handleSimulate} disabled={whatIfLoading} className="w-full" size="lg">
          <Play className="h-4 w-4" />
          <span>{whatIfLoading ? 'Simulating...' : 'Run Counterfactual Simulation'}</span>
        </Button>

        {error ? (
          <div className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-sm text-danger">
            {error}
          </div>
        ) : null}

        {whatIfResult ? (
          <div className="rounded-2xl border border-teal-200 bg-teal-50/60 p-5">
            <div className="flex flex-wrap items-center justify-between gap-4">
              <div>
                <span className="text-sm font-semibold uppercase tracking-wide text-teal-800">
                  Simulated Churn Probability
                </span>
                <div className="mt-1 flex items-baseline gap-2.5">
                  <span className="font-mono text-3xl font-extrabold tabular-nums text-ink">
                    {(whatIfResult.simulated_probability * 100).toFixed(1)}%
                  </span>
                  <span className="inline-flex items-center gap-0.5 font-mono text-base font-bold text-accent-strong">
                    <ArrowDownRight className="h-4 w-4" />
                    {(whatIfResult.delta_probability * 100).toFixed(1)} pts
                  </span>
                </div>
              </div>
              <RiskBadge tier={whatIfResult.simulated_risk_tier} />
            </div>

            <div className="mt-4 grid grid-cols-2 gap-3 border-t border-teal-200/70 pt-3 text-base">
              <div>
                <span className="text-sm text-ink-muted">Baseline Risk</span>
                <div className="font-mono font-semibold text-ink">
                  {(whatIfResult.baseline_probability * 100).toFixed(1)}%
                </div>
              </div>
              <div>
                <span className="text-sm text-ink-muted">Est. Revenue Saved</span>
                <div className="font-mono font-bold text-success">
                  {formatINR(whatIfResult.expected_revenue_saved)}
                </div>
              </div>
            </div>
          </div>
        ) : null}
      </div>
    </Card>
  )
}
