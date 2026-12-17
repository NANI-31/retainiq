import { CheckCircle2, Loader2, XCircle } from 'lucide-react'
import { useDispatch } from 'react-redux'
import { JOB_STATUS } from '@/config/constants'
import { setActiveJob } from '@/store/slices/customersSlice'

export function BatchJobBanner({ job }) {
  const dispatch = useDispatch()
  if (!job) return null

  const isDone = job.status === JOB_STATUS.COMPLETED
  const isFailed = job.status === JOB_STATUS.FAILED

  return (
    <div
      className={`flex flex-wrap items-center justify-between gap-4 rounded-2xl border px-5 py-3.5 text-base ${
        isFailed
          ? 'border-rose-200 bg-rose-50 text-danger'
          : isDone
            ? 'border-emerald-200 bg-emerald-50 text-emerald-900'
            : 'border-teal-200 bg-teal-50 text-teal-900'
      }`}
    >
      <div className="flex items-center gap-3">
        {isFailed ? (
          <XCircle className="h-5 w-5 text-danger" />
        ) : isDone ? (
          <CheckCircle2 className="h-5 w-5 text-success" />
        ) : (
          <Loader2 className="h-5 w-5 animate-spin text-accent" />
        )}
        <div>
          <div className="font-semibold">
            {isFailed
              ? 'Batch scoring failed'
              : isDone
                ? `Batch scoring completed (${job.processed_rows} customers scored)`
                : `Scoring customer batch... (${job.processed_rows || 0}/${job.total_rows || 0})`}
          </div>
          {job.error_message ? <div className="text-sm">{job.error_message}</div> : null}
        </div>
      </div>

      <div className="flex items-center gap-3">
        <span className="font-mono text-sm font-bold">{job.progress ?? 0}%</span>
        {isDone || isFailed ? (
          <button
            type="button"
            onClick={() => dispatch(setActiveJob(null))}
            className="cursor-pointer text-sm font-semibold underline"
          >
            Dismiss
          </button>
        ) : null}
      </div>
    </div>
  )
}
