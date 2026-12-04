import { AlertCircle, ArrowRight, ExternalLink, FileVideo, UploadCloud, X } from 'lucide-react'
import { useRef, useState } from 'react'
import { startSampleJob, uploadSquatVideo } from '../api/client'
import { RequirementsPanel } from '../components/RequirementsPanel'
import { SampleGallery } from '../components/SampleGallery'
import type { JobStatus, PublicConfig } from '../types'

interface UploadPageProps {
  config: PublicConfig
  onJobStarted: (job: JobStatus) => void
}

function checkVideoDurationClient(file: File): Promise<number | null> {
  return new Promise((resolve) => {
    const url = URL.createObjectURL(file)
    const video = document.createElement('video')
    video.preload = 'metadata'
    video.onloadedmetadata = () => {
      const dur = Number.isFinite(video.duration) ? video.duration : null
      URL.revokeObjectURL(url)
      resolve(dur)
    }
    video.onerror = () => {
      URL.revokeObjectURL(url)
      resolve(null)
    }
    video.src = url
  })
}

export function UploadPage({ config, onJobStarted }: UploadPageProps) {
  const inputRef = useRef<HTMLInputElement | null>(null)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [dragActive, setDragActive] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [progress, setProgress] = useState(0)
  const [error, setError] = useState<string | null>(null)

  const validateAndSelect = async (file: File) => {
    setError(null)
    const ext = '.' + (file.name.split('.').pop() || '').toLowerCase()
    if (!config.supported_extensions.includes(ext)) {
      setSelectedFile(null)
      setError(`This file type (${ext || 'unknown'}) isn't supported. Use ${config.supported_formats.join(', ')}.`)
      return
    }
    const sizeMb = file.size / (1024 * 1024)
    if (sizeMb > config.max_upload_mb) {
      setSelectedFile(null)
      setError(`File size (${sizeMb.toFixed(1)} MB) exceeds the ${config.max_upload_mb} MB limit.`)
      return
    }
    const dur = await checkVideoDurationClient(file)
    if (dur !== null && dur > config.max_duration_s) {
      setSelectedFile(null)
      setError(`Video duration (${dur.toFixed(1)}s) exceeds the ${config.max_duration_s}s limit. Trim the clip and retry.`)
      return
    }
    setSelectedFile(file)
  }

  const handleUpload = async () => {
    if (!selectedFile || uploading) return
    setError(null)
    setUploading(true)
    setProgress(0)
    try {
      const job = await uploadSquatVideo(selectedFile, setProgress)
      onJobStarted(job)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed')
      setUploading(false)
    }
  }

  const handleSample = async (sampleId: string) => {
    if (uploading) return
    setError(null)
    setUploading(true)
    try {
      const job = await startSampleJob(sampleId)
      onJobStarted(job)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to start sample')
      setUploading(false)
    }
  }

  return (
    <main className="mx-auto max-w-[1280px] px-5 pb-20 pt-12 sm:px-8 sm:pt-16">
      <div className="max-w-3xl">
        <h1 className="font-display text-4xl font-extrabold leading-[1.05] text-stone-900 sm:text-6xl">
          Did your squat hit depth?
        </h1>
        <p className="mt-5 max-w-2xl text-lg leading-relaxed text-stone-600">
          Upload a side-view clip. We track your body and the bar, find every rep, and check each one against the {config.standard_name}. If something can't be seen, we say so instead of guessing.
        </p>
      </div>

      <div className="mt-10 grid gap-6 lg:grid-cols-12">
        <div className="space-y-6 lg:col-span-7">
          <div className="card p-3">
            <div
              onDragOver={(e) => { e.preventDefault(); setDragActive(true) }}
              onDragLeave={() => setDragActive(false)}
              onDrop={(e) => {
                e.preventDefault(); setDragActive(false)
                const f = e.dataTransfer.files?.[0]
                if (f) validateAndSelect(f)
              }}
              onClick={() => !uploading && inputRef.current?.click()}
              className={`flex min-h-[300px] cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-12 text-center transition ${
                dragActive ? 'border-acc-500 bg-acc-50'
                : selectedFile ? 'border-emerald-400 bg-emerald-50/60'
                : 'border-stone-300 bg-stone-50 hover:border-acc-400 hover:bg-acc-50/50'
              }`}
            >
              <input
                ref={inputRef} type="file" accept={config.supported_extensions.join(',')} className="hidden"
                onChange={(e) => { const f = e.target.files?.[0]; if (f) validateAndSelect(f) }}
              />
              <div className={`mb-5 flex h-16 w-16 items-center justify-center rounded-xl ${selectedFile ? 'bg-emerald-100 text-emerald-700' : 'bg-white text-acc-600 shadow-card'}`}>
                {selectedFile ? <FileVideo className="h-8 w-8" /> : <UploadCloud className="h-8 w-8" />}
              </div>
              {selectedFile ? (
                <>
                  <p className="max-w-full truncate font-display text-xl font-bold text-stone-900">{selectedFile.name}</p>
                  <p className="mt-1 text-sm text-stone-500">{(selectedFile.size / (1024 * 1024)).toFixed(1)} MB · ready to analyze</p>
                </>
              ) : (
                <>
                  <p className="font-display text-xl font-bold text-stone-900">Drop your squat video here</p>
                  <p className="mt-1 text-stone-500">or <span className="font-semibold text-acc-700 underline underline-offset-2">browse files</span></p>
                  <p className="mt-4 text-sm text-stone-400">{config.supported_formats.join(', ')} · up to {config.max_duration_s}s · {config.max_upload_mb} MB</p>
                </>
              )}
            </div>

            {error && (
              <div className="mx-2 mt-3 flex items-start gap-2.5 rounded-xl border border-rose-200 bg-rose-50 p-5 text-sm text-rose-800">
                <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                <span>{error}</span>
              </div>
            )}

            {uploading && (
              <div className="mx-2 mt-4">
                <div className="mb-1.5 flex justify-between text-sm text-stone-600">
                  <span>Uploading…</span><span className="font-mono-tech">{progress}%</span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-stone-200">
                  <div style={{ width: `${progress}%` }} className="h-full rounded-full bg-acc-600 transition-all duration-150" />
                </div>
              </div>
            )}

            <div className="flex items-center justify-end gap-3 p-3">
              {selectedFile && !uploading && (
                <button type="button" onClick={() => { setSelectedFile(null); setError(null) }}
                  className="inline-flex items-center gap-1.5 rounded-lg px-4 py-2.5 text-sm font-medium text-stone-600 hover:bg-stone-100">
                  <X className="h-4 w-4" /> Remove
                </button>
              )}
              <button type="button" disabled={!selectedFile || uploading} onClick={handleUpload}
                className="inline-flex items-center gap-2 rounded-lg bg-acc-600 px-6 py-3 text-[15px] font-semibold text-white shadow-sm transition hover:bg-acc-700 disabled:cursor-not-allowed disabled:bg-stone-200 disabled:text-stone-400">
                Analyze my squat <ArrowRight className="h-4 w-4" />
              </button>
            </div>
          </div>

          <SampleGallery samples={config.samples} onRunSample={handleSample} disabled={uploading} />

          <p className="text-sm text-stone-500">
            Need test footage? Search free stock clips on{' '}
            <a className="inline-flex items-center gap-0.5 font-medium text-acc-700 underline underline-offset-2" href="https://www.pexels.com/search/videos/barbell%20squat/" target="_blank" rel="noreferrer">Pexels<ExternalLink className="h-3 w-3" /></a>{' '}or{' '}
            <a className="inline-flex items-center gap-0.5 font-medium text-acc-700 underline underline-offset-2" href="https://pixabay.com/videos/search/barbell%20squat/" target="_blank" rel="noreferrer">Pixabay<ExternalLink className="h-3 w-3" /></a>.
            Pick side-on, full-body, landscape clips of {config.min_resolution_short_side}p or higher.
          </p>
        </div>

        <div className="lg:col-span-5">
          <RequirementsPanel config={config} />
        </div>
      </div>
    </main>
  )
}
