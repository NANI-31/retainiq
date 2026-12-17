import { useEffect } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { JOB_STATUS } from '@/config/constants'
import { apiClient } from '@/lib/apiClient'
import { setActiveJob } from '@/store/slices/customersSlice'

export function useJobPolling(onComplete, intervalMs = 1500) {
  const dispatch = useDispatch()
  const activeJob = useSelector((state) => state.customers.activeJob)

  const jobId = activeJob?.id
  const status = activeJob?.status
  const shouldPoll = Boolean(
    jobId && (status === JOB_STATUS.QUEUED || status === JOB_STATUS.RUNNING),
  )

  useEffect(() => {
    if (!shouldPoll || !jobId) return undefined
    let active = true

    const timer = window.setInterval(async () => {
      try {
        const res = await apiClient.get(`/jobs/${jobId}`)
        if (!active) return
        dispatch(setActiveJob(res.data))
        if (
          res.data.status === JOB_STATUS.COMPLETED ||
          res.data.status === JOB_STATUS.FAILED
        ) {
          if (onComplete) onComplete(res.data)
        }
      } catch {
        // Keep polling transiently unless unmounted
      }
    }, intervalMs)

    return () => {
      active = false
      window.clearInterval(timer)
    }
  }, [dispatch, intervalMs, jobId, onComplete, shouldPoll])

  return activeJob
}
