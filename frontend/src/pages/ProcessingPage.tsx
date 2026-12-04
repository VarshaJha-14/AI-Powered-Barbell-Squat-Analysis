import { useEffect, useState } from 'react'
import { fetchJobStatus } from '../api/client'
import { StatusStepper } from '../components/StatusStepper'
import type { JobStatus } from '../types'

interface ProcessingPageProps {
  initialStatus: JobStatus
  onComplete: (status: JobStatus) => void
  onRetry: () => void
}

export function ProcessingPage({ initialStatus, onComplete, onRetry }: ProcessingPageProps) {
  const [status, setStatus] = useState<JobStatus>(initialStatus)

  useEffect(() => {
    let active = true
    const poll = async () => {
      try {
        const next = await fetchJobStatus(initialStatus.job_id)
        if (!active) return
        setStatus(next)
        if (next.state === 'COMPLETE' || next.state === 'COMPLETE_WITH_WARNINGS') {
          onComplete(next)
          return
        }
        if (next.state === 'FAILED') {
          return
        }
      } catch {
        // Retry on transient poll glitch
      }
      if (active) {
        setTimeout(poll, 750)
      }
    }
    const timer = setTimeout(poll, 500)
    return () => {
      active = false
      clearTimeout(timer)
    }
  }, [initialStatus.job_id, onComplete])

  return <StatusStepper status={status} onRetry={onRetry} />
}
