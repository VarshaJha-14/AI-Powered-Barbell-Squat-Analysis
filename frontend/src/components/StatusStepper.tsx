import { AlertTriangle, Check, Loader2, RotateCcw } from 'lucide-react'
import type { JobStage, JobStatus } from '../types'

const STAGES: Array<{ id: JobStage; label: string; hint: string; timingKey: string }> = [
  { id: 'VALIDATING', label: 'Checking your video', hint: 'Format, length and resolution', timingKey: 'validate' },
  { id: 'NORMALIZING', label: 'Preparing frames', hint: 'Fixing rotation and frame rate', timingKey: 'normalize' },
  { id: 'TRACKING_BODY', label: 'Finding your body', hint: 'Hips, knees, ankles, shoulders', timingKey: 'pose' },
  { id: 'TRACKING_BAR', label: 'Following the bar', hint: 'Plate position through the lift', timingKey: 'bar' },
  { id: 'DETECTING_REPS', label: 'Counting reps', hint: 'Finding the bottom of each squat', timingKey: 'reps' },
  { id: 'MEASURING', label: 'Measuring angles', hint: 'Depth, back angle, bar path', timingKey: 'measure' },
  { id: 'ASSESSING', label: 'Writing your feedback', hint: 'Checking against the reference', timingKey: 'assess' },
]

export function StatusStepper({ status, onRetry }: { status: JobStatus; onRetry: () => void }) {
  const currentIdx = STAGES.findIndex((s) => s.id === status.stage)
  const isFailed = status.state === 'FAILED'
  const done = status.stage === 'COMPLETE' ? STAGES.length : Math.max(0, currentIdx)
  const pct = Math.round((done / STAGES.length) * 100)

  return (
    <div className="mx-auto max-w-2xl px-5 py-12 sm:py-16">
      <p className="text-sm font-medium text-stone-500">{status.source_filename}{status.is_sample ? ' · sample' : ''}</p>
      <h1 className="mt-1 font-display text-3xl font-extrabold sm:text-4xl">
        {isFailed ? "We couldn't finish this one" : 'Analyzing your squat…'}
      </h1>

      {!isFailed && (
        <div className="mt-6">
          <div className="h-2 overflow-hidden rounded-full bg-stone-200">
            <div style={{ width: `${Math.max(pct, 6)}%` }} className="h-full rounded-full bg-acc-600 transition-all duration-500" />
          </div>
          <div className="mt-2 flex justify-between text-sm text-stone-500">
            <span>Step {Math.min(done + 1, STAGES.length)} of {STAGES.length}</span>
            <span className="font-mono-tech">{status.elapsed_s.toFixed(0)}s</span>
          </div>
        </div>
      )}

      <ol className="card mt-8 divide-y divide-stone-100 overflow-hidden">
        {STAGES.map((stage, idx) => {
          const complete = status.stage === 'COMPLETE' || (currentIdx > idx && !isFailed) || (status.timings_s[stage.timingKey] != null && !isFailed)
          const active = !isFailed && status.stage === stage.id && status.state !== 'COMPLETE'
          const errHere = isFailed && status.error?.stage === stage.id
          return (
            <li key={stage.id} className={`flex items-center gap-5 px-5 py-4 transition ${active ? 'bg-acc-50' : ''} ${!complete && !active && !errHere ? 'opacity-50' : ''}`}>
              <span className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-full text-sm font-semibold ${
                errHere ? 'bg-rose-100 text-rose-700' : complete ? 'bg-emerald-100 text-emerald-700' : active ? 'bg-acc-600 text-white' : 'bg-stone-100 text-stone-500'}`}>
                {errHere ? '!' : complete ? <Check className="h-4 w-4" /> : active ? <Loader2 className="h-4 w-4 animate-spin" /> : idx + 1}
              </span>
              <div className="min-w-0 flex-1">
                <div className={`font-semibold ${errHere ? 'text-rose-700' : 'text-stone-900'}`}>{stage.label}</div>
                <div className="text-sm text-stone-500">{stage.hint}</div>
              </div>
              {complete && status.timings_s[stage.timingKey] != null && (
                <span className="font-mono-tech text-sm text-stone-400">{status.timings_s[stage.timingKey]!.toFixed(1)}s</span>
              )}
            </li>
          )
        })}
      </ol>

      {status.warnings?.length > 0 && (
        <div className="mt-5 space-y-2">
          {status.warnings.map((w, i) => (
            <div key={i} className="flex gap-2.5 rounded-xl border border-amber-200 bg-amber-50 p-5 text-sm text-amber-800">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" /><span>{w.message}</span>
            </div>
          ))}
        </div>
      )}

      {isFailed && status.error && (
        <div className="mt-6 rounded-xl border border-rose-200 bg-rose-50 p-6">
          <p className="text-lg font-semibold text-rose-900">{status.error.user_message}</p>
          {status.error.next_action && <p className="mt-2 text-rose-800/90"><strong>Try this:</strong> {status.error.next_action}</p>}
          <p className="mt-3 font-mono-tech text-xs text-rose-700/70">{status.error.error_code} · {status.error.stage}</p>
          <button type="button" onClick={onRetry}
            className="mt-5 inline-flex items-center gap-2 rounded-lg bg-ink px-5 py-2.5 text-sm font-semibold text-white hover:bg-stone-700">
            <RotateCcw className="h-4 w-4" /> Upload another video
          </button>
        </div>
      )}
    </div>
  )
}
