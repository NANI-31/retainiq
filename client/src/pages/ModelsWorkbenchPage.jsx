import { Check, Loader2, SlidersHorizontal } from 'lucide-react'
import { useEffect, useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { DriftPanel } from '@/components/analytics/DriftPanel'
import { ThresholdEconomicsChart } from '@/components/analytics/ThresholdEconomicsChart'
import { Badge } from '@/components/ui/Badge'
import { Button } from '@/components/ui/Button'
import { Card, CardHeader, CardTitle } from '@/components/ui/Card'
import { ROLES } from '@/config/constants'
import {
  activateThreshold,
  fetchModelsAndDrift,
  fetchOverviewAnalytics,
  simulateThresholdCurve,
} from '@/store/slices/analyticsSlice'
import { updateOrgThresholdLocal } from '@/store/slices/authSlice'
import { formatINR } from '@/lib/formatCurrency'

export default function ModelsWorkbenchPage() {
  const dispatch = useDispatch()
  const { user } = useSelector((state) => state.auth)
  const { modelsData, simulatedEconomics, driftReport, simulating } = useSelector(
    (state) => state.analytics,
  )

  const [costOverrides, setCostOverrides] = useState(null)
  const [activationMsg, setActivationMsg] = useState('')
  const [activating, setActivating] = useState(false)

  useEffect(() => {
    dispatch(fetchModelsAndDrift())
  }, [dispatch])

  const defaultCosts = modelsData?.cost_config || {
    fn_cost: 5000,
    fp_cost: 350,
    intervention_cost: 400,
    save_rate: 0.35,
  }
  const activeCosts = costOverrides || defaultCosts

  const economics = simulatedEconomics || modelsData?.threshold_economics
  const optimalPoint = economics?.optimal_by_savings
  const canEditThreshold = user?.role === ROLES.ADMIN || user?.role === ROLES.ANALYST

  const handleCostChange = (key, value) => {
    setActivationMsg('')
    setCostOverrides({ ...activeCosts, [key]: value })
  }

  const handleSimulate = () => {
    setActivationMsg('')
    dispatch(simulateThresholdCurve(activeCosts))
  }

  const handleActivate = async () => {
    if (!optimalPoint) return
    setActivating(true)
    setActivationMsg('')
    const res = await dispatch(
      activateThreshold({
        decision_threshold: optimalPoint.threshold,
        ...activeCosts,
      }),
    )
    setActivating(false)
    if (activateThreshold.fulfilled.match(res)) {
      dispatch(updateOrgThresholdLocal(res.payload.decision_threshold))
      dispatch(fetchOverviewAnalytics())
      dispatch(fetchModelsAndDrift())
      setActivationMsg(
        `Activated threshold ${(res.payload.decision_threshold * 100).toFixed(0)}% (${res.payload.re_tiered_customers} customers re-tiered).`,
      )
    }
  }

  if (!modelsData) {
    return (
      <div className="flex min-h-[45vh] items-center justify-center text-ink-muted">
        <Loader2 className="h-6 w-6 animate-spin text-accent" />
      </div>
    )
  }

  const models = modelsData.comparison?.models || []
  const selectedAlg = modelsData.comparison?.selected_algorithm
  const topFeatures = (modelsData.evaluation?.permutation_importance || []).slice(0, 8)

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight text-ink">
            Models &amp; Cost-Threshold Workbench
          </h1>
          <p className="mt-1 text-base text-ink-muted">
            Cross-validated Scikit-learn benchmark, probability calibration, and dollar-weighted threshold optimization.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <Badge tone="teal">Active: {selectedAlg}</Badge>
          <Badge tone="neutral">
            Org Threshold: {((modelsData.decision_threshold ?? 0.35) * 100).toFixed(0)}%
          </Badge>
        </div>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Calibrated Model Comparison (Held-Out Test Split)</CardTitle>
          <span className="text-sm text-ink-muted">5-fold StratifiedKFold + Sigmoid Calibration</span>
        </CardHeader>

        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-left text-base">
            <thead>
              <tr className="border-b border-line text-sm font-semibold uppercase tracking-wide text-ink-muted">
                <th className="py-2.5 pr-4">Algorithm</th>
                <th className="py-2.5 pr-4 text-right">CV PR-AUC</th>
                <th className="py-2.5 pr-4 text-right">Test ROC-AUC</th>
                <th className="py-2.5 pr-4 text-right">Test PR-AUC</th>
                <th className="py-2.5 pr-4 text-right">F1 (0.50)</th>
                <th className="py-2.5 pr-4 text-right">F2 (0.50)</th>
                <th className="py-2.5 text-right">Brier Score</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {models.map((m) => {
                const cal = m.test_calibrated
                const isSelected = m.algorithm === selectedAlg
                return (
                  <tr key={m.algorithm} className={isSelected ? 'bg-teal-50/40' : ''}>
                    <td className="py-3 pr-4 font-mono font-semibold text-ink">
                      <span>{m.algorithm}</span>
                      {isSelected ? (
                        <Badge tone="teal" className="ml-2">
                          Selected
                        </Badge>
                      ) : null}
                    </td>
                    <td className="py-3 pr-4 text-right font-mono tabular-nums">{m.cv_pr_auc.toFixed(4)}</td>
                    <td className="py-3 pr-4 text-right font-mono tabular-nums">{cal.roc_auc.toFixed(4)}</td>
                    <td className="py-3 pr-4 text-right font-mono font-bold tabular-nums text-ink">
                      {cal.pr_auc.toFixed(4)}
                    </td>
                    <td className="py-3 pr-4 text-right font-mono tabular-nums">{cal.f1.toFixed(4)}</td>
                    <td className="py-3 pr-4 text-right font-mono tabular-nums">{cal.f2.toFixed(4)}</td>
                    <td className="py-3 text-right font-mono tabular-nums">{cal.brier_score.toFixed(4)}</td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </Card>

      <Card>
        <CardHeader>
          <div>
            <CardTitle>Cost-Sensitive Threshold Optimizer</CardTitle>
            <p className="mt-1 text-base text-ink-muted">
              Maximize Expected Net Retention Savings instead of locking probabilities to 0.50.
            </p>
          </div>
          {optimalPoint ? (
            <Badge tone="success">
              Optimal: {(optimalPoint.threshold * 100).toFixed(0)}% · Net{' '}
              {optimalPoint.expected_net_savings >= 0 ? '+' : ''}
              {formatINR(optimalPoint.expected_net_savings)}
            </Badge>
          ) : null}
        </CardHeader>

        <div className="grid gap-6 lg:grid-cols-12">
          <div className="space-y-4 lg:col-span-4">
            <div>
              <label className="mb-1 flex justify-between text-sm font-semibold text-ink-muted">
                <span>Missed Churn Cost (FN)</span>
                <span className="font-mono text-ink">{formatINR(activeCosts.fn_cost)}</span>
              </label>
              <input
                type="number"
                min={500}
                step={100}
                value={activeCosts.fn_cost}
                onChange={(e) => handleCostChange('fn_cost', Number(e.target.value))}
                className="h-11 w-full rounded-xl border border-line bg-surface px-3 font-mono text-base text-ink outline-none focus:border-accent"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1 block text-sm font-semibold text-ink-muted">
                  Intervention (₹)
                </label>
                <input
                  type="number"
                  min={0}
                  step={50}
                  value={activeCosts.intervention_cost}
                  onChange={(e) => handleCostChange('intervention_cost', Number(e.target.value))}
                  className="h-11 w-full rounded-xl border border-line bg-surface px-3 font-mono text-base text-ink outline-none focus:border-accent"
                />
              </div>
              <div>
                <label className="mb-1 block text-sm font-semibold text-ink-muted">
                  False Alarm (FP ₹)
                </label>
                <input
                  type="number"
                  min={0}
                  step={50}
                  value={activeCosts.fp_cost}
                  onChange={(e) => handleCostChange('fp_cost', Number(e.target.value))}
                  className="h-11 w-full rounded-xl border border-line bg-surface px-3 font-mono text-base text-ink outline-none focus:border-accent"
                />
              </div>
            </div>

            <div>
              <div className="mb-1 flex justify-between text-sm font-semibold text-ink-muted">
                <span>Retention Offer Save Rate</span>
                <span className="font-mono text-ink">{Math.round(activeCosts.save_rate * 100)}%</span>
              </div>
              <input
                type="range"
                min={0.1}
                max={0.8}
                step={0.05}
                value={activeCosts.save_rate}
                onChange={(e) => handleCostChange('save_rate', Number(e.target.value))}
                className="w-full accent-teal-600"
              />
            </div>

            <div className="flex flex-col gap-2 pt-1">
              <Button variant="secondary" onClick={handleSimulate} disabled={simulating}>
                <SlidersHorizontal className="h-4 w-4" />
                <span>{simulating ? 'Simulating...' : 'Simulate Cost Curve'}</span>
              </Button>
              {canEditThreshold && optimalPoint ? (
                <Button onClick={handleActivate} disabled={activating}>
                  <Check className="h-4 w-4" />
                  <span>
                    {activating
                      ? 'Applying...'
                      : `Activate ${(optimalPoint.threshold * 100).toFixed(0)}% for Org`}
                  </span>
                </Button>
              ) : null}
            </div>

            {activationMsg ? (
              <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-sm font-semibold text-emerald-900">
                {activationMsg}
              </div>
            ) : null}
          </div>

          <div className="space-y-4 lg:col-span-8">
            <ThresholdEconomicsChart
              curve={economics?.curve || []}
              optimalThreshold={optimalPoint?.threshold ?? 0.35}
            />
            {optimalPoint ? (
              <div className="grid grid-cols-2 gap-3 rounded-xl bg-elevated/60 p-4 text-base sm:grid-cols-4">
                <div>
                  <span className="text-sm text-ink-muted">Recall</span>
                  <div className="font-mono font-bold text-ink">
                    {(optimalPoint.recall * 100).toFixed(1)}%
                  </div>
                </div>
                <div>
                  <span className="text-sm text-ink-muted">Precision</span>
                  <div className="font-mono font-bold text-ink">
                    {(optimalPoint.precision * 100).toFixed(1)}%
                  </div>
                </div>
                <div>
                  <span className="text-sm text-ink-muted">F2 Score</span>
                  <div className="font-mono font-bold text-ink">{optimalPoint.f2.toFixed(4)}</div>
                </div>
                <div>
                  <span className="text-sm text-ink-muted">Gross Saved</span>
                  <div className="font-mono font-bold text-success">
                    {formatINR(optimalPoint.gross_saved)}
                  </div>
                </div>
              </div>
            ) : null}
          </div>
        </div>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Global Feature Importance (Permutation PR-AUC Drop)</CardTitle>
        </CardHeader>
        <div className="grid gap-3 sm:grid-cols-2">
          {topFeatures.map((feat) => (
            <div
              key={feat.feature}
              className="flex items-center justify-between rounded-xl border border-line bg-canvas px-4 py-3 text-base"
            >
              <span className="font-mono font-semibold text-ink">{feat.feature}</span>
              <span className="font-mono font-bold text-accent">
                +{feat.importance_mean.toFixed(4)}
              </span>
            </div>
          ))}
        </div>
      </Card>

      <DriftPanel drift={driftReport} />
    </div>
  )
}
