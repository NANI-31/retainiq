import * as Dialog from '@radix-ui/react-dialog'
import { FileSpreadsheet, Upload, X } from 'lucide-react'
import { useState } from 'react'
import { useDispatch } from 'react-redux'
import { Button } from '@/components/ui/Button'
import { uploadCustomersCsv } from '@/store/slices/customersSlice'

export function CsvUploadModal({ open, onOpenChange }) {
  const dispatch = useDispatch()
  const [file, setFile] = useState(null)
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!file) return
    setSubmitting(true)
    setError('')
    const res = await dispatch(uploadCustomersCsv(file))
    setSubmitting(false)
    if (uploadCustomersCsv.fulfilled.match(res)) {
      setFile(null)
      onOpenChange(false)
    } else {
      setError(res.payload || 'Failed to upload CSV.')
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
                Import &amp; Batch Score Customer CSV
              </Dialog.Title>
              <Dialog.Description className="mt-1 text-base text-ink-muted">
                Upload Telco-formatted customer rows (max 10,000). Records are archived and scored asynchronously.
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

            <label className="flex cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-line bg-canvas px-6 py-8 text-center transition hover:border-accent">
              <FileSpreadsheet className="h-8 w-8 text-accent" />
              <span className="mt-3 text-base font-semibold text-ink">
                {file ? file.name : 'Choose a .csv customer batch file'}
              </span>
              <span className="mt-1 text-sm text-ink-muted">
                Requires customerID, tenure, Contract, MonthlyCharges
              </span>
              <input
                type="file"
                accept=".csv,text/csv"
                className="hidden"
                onChange={(e) => setFile(e.target.files?.[0] || null)}
              />
            </label>

            <div className="flex justify-end gap-2.5 pt-2">
              <Button variant="secondary" onClick={() => onOpenChange(false)}>
                Cancel
              </Button>
              <Button type="submit" disabled={!file || submitting}>
                <Upload className="h-4 w-4" />
                <span>{submitting ? 'Uploading...' : 'Upload & Score Batch'}</span>
              </Button>
            </div>
          </form>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  )
}
