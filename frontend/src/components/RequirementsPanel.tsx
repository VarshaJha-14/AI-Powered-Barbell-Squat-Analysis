import { Check, Lock } from 'lucide-react'
import type { PublicConfig } from '../types'

export function RequirementsPanel({ config }: { config: PublicConfig }) {
  return (
    <aside className="card p-7">
      <h2 className="font-display text-xl font-bold">How to film it</h2>
      <p className="mt-1 text-sm text-stone-500">Five things that decide whether the analysis works.</p>

      <ol className="mt-5 space-y-4">
        {config.recording_tips.map((tip, idx) => (
          <li key={idx} className="flex gap-3.5">
            <span className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-acc-50 text-xs font-bold text-acc-700">
              {idx + 1}
            </span>
            <span className="text-[15px] leading-snug text-stone-700">{tip}</span>
          </li>
        ))}
      </ol>

      <div className="mt-6 rounded-xl bg-stone-50 p-4">
        <div className="mb-2 text-xs font-semibold uppercase tracking-wide text-stone-500">Limits</div>
        <ul className="grid grid-cols-2 gap-x-4 gap-y-1.5 text-sm text-stone-700">
          <li className="flex items-center gap-1.5"><Check className="h-3.5 w-3.5 text-emerald-600" />{config.supported_formats.join(' · ')}</li>
          <li className="flex items-center gap-1.5"><Check className="h-3.5 w-3.5 text-emerald-600" />Up to {config.max_duration_s}s</li>
          <li className="flex items-center gap-1.5"><Check className="h-3.5 w-3.5 text-emerald-600" />Up to {config.max_upload_mb} MB</li>
          <li className="flex items-center gap-1.5"><Check className="h-3.5 w-3.5 text-emerald-600" />{config.min_resolution_short_side}p or higher</li>
        </ul>
      </div>

      <p className="mt-5 flex gap-2.5 text-sm leading-relaxed text-stone-500">
        <Lock className="mt-0.5 h-4 w-4 shrink-0 text-stone-400" />
        <span>
          Video is processed on the server and deleted after {config.retention_hours}h (or right away from the results page). Video is never sent to an AI model.
        </span>
      </p>
    </aside>
  )
}
