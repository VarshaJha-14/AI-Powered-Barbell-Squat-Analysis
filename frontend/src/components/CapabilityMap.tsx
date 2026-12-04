import { CheckCircle2, EyeOff, HelpCircle, Ruler } from 'lucide-react'
import type { CapabilityMapEntry } from '../types'

export function CapabilityMap({ entries }: { entries: CapabilityMapEntry[] }) {
  return (
    <div className="space-y-4">
      <p className="leading-relaxed text-stone-600">
        Every criterion in the standard is listed here: what this side-view video can be judged on, what is only measured (no pass/fail limit in the reference), and what a side camera can't see.
      </p>
      <div className="space-y-4">
        {entries.map((e) => {
          const threshold = e.status_summary === 'Assessed with threshold'
          const measured = e.status_summary === 'Measured (report only)'
          const proxy = e.assessability === 'proxy_only'
          const tone = threshold ? 'bg-emerald-100 text-emerald-800' : measured ? 'bg-acc-50 text-acc-700' : proxy ? 'bg-amber-100 text-amber-800' : 'bg-stone-100 text-stone-600'
          const Icon = threshold ? CheckCircle2 : measured ? Ruler : proxy ? HelpCircle : EyeOff
          return (
            <div key={e.criterion_id} className="card p-4">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <h3 className="font-bold text-stone-900">{e.criterion_name}</h3>
                  <p className="text-sm text-stone-500">{e.plain_name}</p>
                </div>
                <span className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1 text-xs font-bold ${tone}`}>
                  <Icon className="h-3.5 w-3.5" />{e.status_summary}
                </span>
              </div>
              <div className="mt-2 flex flex-wrap items-center gap-1.5 text-xs font-semibold">
                {e.counts.meets_standard > 0 && <span className="rounded-lg bg-emerald-100 px-2 py-0.5 text-emerald-800">{e.counts.meets_standard} pass</span>}
                {e.counts.does_not_meet_standard > 0 && <span className="rounded-lg bg-rose-100 px-2 py-0.5 text-rose-800">{e.counts.does_not_meet_standard} fail</span>}
                {e.counts.cannot_assess > 0 && <span className="rounded-lg bg-stone-100 px-2 py-0.5 text-stone-600">{e.counts.cannot_assess} couldn't judge</span>}
                <span className="font-mono-tech font-normal text-stone-400">Ref p.{e.reference_pages.join(', ')}</span>
              </div>
              <p className="mt-2 text-sm leading-relaxed text-stone-600">{e.reason}</p>
            </div>
          )
        })}
      </div>
    </div>
  )
}
