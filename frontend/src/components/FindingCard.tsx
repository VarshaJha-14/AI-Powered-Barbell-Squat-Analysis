import { ChevronDown, Crosshair } from 'lucide-react'
import type { Finding } from '../types'

const REASONS: Record<string, string> = {
  no_tolerance_in_document: 'Measured, but the reference gives no pass/fail limit',
  not_side_view_observable: "Can't be judged from a side view",
  borderline: 'Too close to call given measurement error',
  occlusion: 'A body point was hidden',
  bar_untracked: "The bar couldn't be tracked",
  video_quality: 'Tracking confidence was low',
  incomplete_rep: 'The rep was incomplete',
}

export function FindingCard({ finding, onInspectEvidence }: { finding: Finding; onInspectEvidence: (frame: number, criterionId: string, rep: number) => void }) {
  const m = finding.evidence.measurement
  const hasVal = m && m.value !== null && m.value !== undefined
  const meets = finding.result === 'meets_standard'
  const fails = finding.result === 'does_not_meet_standard'
  const bar = meets ? 'bg-emerald-500' : fails ? 'bg-rose-500' : 'bg-stone-300'
  const badge = meets ? 'bg-emerald-100 text-emerald-800' : fails ? 'bg-rose-100 text-rose-800' : 'bg-stone-100 text-stone-600'
  const label = meets ? 'Meets standard' : fails ? 'Needs work' : hasVal ? 'Measured' : "Couldn't assess"
  const dp = m?.unit.includes('deg') ? 1 : 3

  return (
    <article className="card relative overflow-hidden">
      <span className={`absolute inset-y-0 left-0 w-1.5 ${bar}`} />
      <div className="p-6 pl-6">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div>
            <h3 className="text-[17px] font-bold leading-snug text-stone-900">{finding.criterion_name}</h3>
            <p className="text-sm text-stone-500">{finding.plain_name}</p>
          </div>
          <span className={`rounded-lg px-3 py-1 text-xs font-bold ${badge}`}>{label}</span>
        </div>

        {hasVal && m && (
          <div className="mt-3 flex items-baseline gap-1.5">
            <span className="font-display text-3xl font-extrabold text-stone-900">{m.value! > 0 && !m.unit.includes('deg') ? '+' : ''}{m.value!.toFixed(dp)}</span>
            <span className="text-sm text-stone-500">{m.unit.replace('deg_from_horizontal', '° from horizontal').replace('deg', '°').replace(/_/g, ' ')}{m.uncertainty != null ? ` ± ${m.uncertainty.toFixed(dp)}` : ''}</span>
          </div>
        )}

        {finding.cannot_assess_reason && (
          <p className="mt-2 text-sm font-medium text-stone-600">{REASONS[finding.cannot_assess_reason] || finding.cannot_assess_reason}</p>
        )}

        <p className="mt-3 leading-relaxed text-stone-800">{finding.explanation}</p>
        {finding.feedback && (
          <div className="mt-3 rounded-xl bg-stone-50 p-5 text-stone-700">
            <span className="font-semibold text-stone-900">What to do: </span>{finding.feedback}
          </div>
        )}

        <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
          {finding.evidence.frame != null ? (
            <button type="button" onClick={() => onInspectEvidence(finding.evidence.frame!, finding.criterion_id, finding.rep)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-acc-50 px-4 py-2 text-sm font-semibold text-acc-700 transition hover:bg-acc-100">
              <Crosshair className="h-4 w-4" /> Jump to {finding.evidence.timestamp_s?.toFixed(1)}s in video
            </button>
          ) : <span />}
        </div>

        <details className="group mt-4 border-t border-stone-100 pt-3 text-sm text-stone-600">
          <summary className="flex cursor-pointer list-none items-center gap-1 font-medium text-stone-500 hover:text-stone-800">
            <ChevronDown className="h-4 w-4 transition group-open:rotate-180" /> Details
          </summary>
          <div className="mt-3 space-y-2">
            <p>{finding.uncertainty}</p>
            <p className="font-mono-tech text-xs text-stone-400">
              {finding.criterion_id} · Ref p.{finding.source.reference_pages.join(', ')}
              {finding.confidence_tier ? ` · ${finding.confidence_tier} support` : ''}
              {m ? ` · ${m.status}` : ''}
              {finding.tolerance_label ? ` · ${finding.tolerance_label}` : ''}
            </p>
          </div>
        </details>
      </div>
    </article>
  )
}
