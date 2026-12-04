import type { JobStatus, OverlayData, PublicConfig, ResultsEnvelope, SkillDocument } from '../types'

const API_BASE = (
  (import.meta as ImportMeta & { env?: Record<string, string | undefined> }).env
    ?.VITE_API_BASE_URL || ''
).replace(/\/$/, '')

const apiUrl = (path: string) => `${API_BASE}${path}`

export async function fetchConfig(): Promise<PublicConfig> {
  const res = await fetch(apiUrl('/api/config'))
  if (!res.ok) throw new Error('Failed to load server configuration')
  return res.json()
}

export async function fetchSkill(): Promise<SkillDocument> {
  const res = await fetch(apiUrl('/api/skill'))
  if (!res.ok) throw new Error('Failed to load squat skill')
  return res.json()
}

export function uploadSquatVideo(
  file: File,
  onProgress: (pct: number) => void,
): Promise<JobStatus> {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest()
    xhr.open('POST', apiUrl('/api/jobs'))

    xhr.upload.onprogress = (ev) => {
      if (ev.lengthComputable) {
        onProgress(Math.round((ev.loaded / ev.total) * 100))
      }
    }

    xhr.onload = () => {
      try {
        const parsed = JSON.parse(xhr.responseText)
        if (xhr.status >= 200 && xhr.status < 300) {
          resolve(parsed as JobStatus)
        } else {
          const detail = parsed?.detail
          const msg =
            (typeof detail === 'object' ? detail?.user_message : detail) ||
            parsed?.user_message ||
            'Upload failed validation.'
          reject(new Error(msg))
        }
      } catch {
        reject(new Error(`Upload failed (${xhr.status})`))
      }
    }

    xhr.onerror = () => {
      reject(new Error('Upload was interrupted due to a network error. Please try again.'))
    }

    const formData = new FormData()
    formData.append('file', file)
    xhr.send(formData)
  })
}

export async function startSampleJob(sampleId: string): Promise<JobStatus> {
  const res = await fetch(apiUrl(`/api/samples/${encodeURIComponent(sampleId)}`), {
    method: 'POST',
  })
  if (!res.ok) {
    const data = await res.json().catch(() => ({}))
    throw new Error(data?.detail || 'Failed to launch sample analysis')
  }
  return res.json()
}

export async function fetchJobStatus(jobId: string): Promise<JobStatus> {
  const res = await fetch(apiUrl(`/api/jobs/${encodeURIComponent(jobId)}`))
  if (!res.ok) throw new Error('Job not found')
  return res.json()
}

export async function fetchOverlay(jobId: string): Promise<OverlayData> {
  const res = await fetch(apiUrl(`/api/jobs/${encodeURIComponent(jobId)}/overlay`))
  if (!res.ok) throw new Error('Overlay data unavailable')
  return res.json()
}

export async function fetchResults(jobId: string): Promise<ResultsEnvelope> {
  const res = await fetch(apiUrl(`/api/jobs/${encodeURIComponent(jobId)}/results`))
  if (!res.ok) throw new Error('Results unavailable')
  return res.json()
}

export async function fetchEvidence(jobId: string): Promise<unknown> {
  const res = await fetch(apiUrl(`/api/jobs/${encodeURIComponent(jobId)}/evidence`))
  if (!res.ok) throw new Error('Evidence unavailable')
  return res.json()
}

export async function reassessJob(jobId: string): Promise<ResultsEnvelope> {
  const res = await fetch(apiUrl(`/api/jobs/${encodeURIComponent(jobId)}/reassess`), {
    method: 'POST',
  })
  if (!res.ok) {
    const data = await res.json().catch(() => ({}))
    throw new Error(data?.detail?.user_message || 'Re-assessment failed')
  }
  return res.json()
}

export async function deleteJob(jobId: string): Promise<void> {
  const res = await fetch(apiUrl(`/api/jobs/${encodeURIComponent(jobId)}`), {
    method: 'DELETE',
  })
  if (!res.ok) throw new Error('Failed to delete job')
}

export function getVideoUrl(jobId: string): string {
  return apiUrl(`/api/jobs/${encodeURIComponent(jobId)}/video`)
}