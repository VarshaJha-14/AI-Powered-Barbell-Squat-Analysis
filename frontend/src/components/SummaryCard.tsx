import { ArrowRight, Check, HelpCircle, X } from 'lucide-react'
import type { ResultsEnvelope } from '../types'

interface SummaryCardProps {
  results: ResultsEnvelope
  onInspectEvidence: (frame: number, criterionId: string, rep: number) => void
}

export function SummaryCard({ results, onInspectEvidence }: SummaryCardProps) {
  const f = results.findings
  const meets = f.filter((x) => x.result === 'meets_standard').length
  const fails = f.filter((x) => x.result === 'does_not_meet_standard').length
  const measured = f.filter((x) => x.result === 'cannot_assess' && x.cannot_assess_reason === 'no_tolerance_in_document').length
  const unseen = f.filter((x) => x.result === 'cannot_assess' && x.cannot_assess_reason !== 'no_tolerance_in_document').length

  const stats = [
    { n: meets, label: 'Meet the standard', icon: Check, tone: 'bg-emerald-50 text-emerald-800', chip: 'bg-emerald-600' },
    { n: fails, label: 'Need work', icon: X, tone: 'bg-rose-50 text-rose-800', chip: 'bg-rose-600' },
    { n: measured + unseen, label: "Couldn't judge", icon: HelpCircle, tone: 'bg-stone-100 text-stone-700', chip: 'bg-stone-500' },
  ]

  return (
    <div className="space-y-7">
      <div className="grid grid-cols-3 gap-3">
        {stats.map(({ n, label, icon: Icon, tone, chip }) => (
          <div key={label} className={`rounded-xl p-5 ${tone}`}>
            <span className={`flex h-6 w-6 items-center justify-center rounded-full text-white ${chip}`}><Icon className="h-3.5 w-3.5" /></span>
            <div className="mt-3 font-display text-4xl font-extrabold leading-none">{n}</div>
            <div className="mt-1.5 text-sm font-medium leading-tight">{label}</div>
          </div>
        ))}
      </div>
      <p className="-mt-3 text-sm text-stone-500">
        Counted across all checks on all reps. {measured > 0 && `${measured} were measured but the reference sets no pass/fail limit; `}{unseen > 0 && `${unseen} weren't visible from this camera angle.`}
      </p>

      <section>
        <h2 className="font-display text-xl font-bold">The short version</h2>
        <p className="mt-2 text-[17px] leading-relaxed text-stone-800">{results.overall_narrative}</p>
        {results.key_observations.length > 0 && (
          <ul className="mt-4 space-y-2 text-stone-700">
            {results.key_observations.map((o, i) => (
              <li key={i} className="flex gap-3"><span className="mt-2.5 h-1.5 w-1.5 shrink-0 rounded-full bg-stone-400" /><span>{o}</span></li>
            ))}
          </ul>
        )}
      </section>

      {results.fix_first.length > 0 && (
        <section>
          <h2 className="font-display text-xl font-bold">Fix this first</h2>
          <div className="mt-3 space-y-4">
            {results.fix_first.map((item, idx) => (
              <div key={`${item.rep}-${item.criterion_id}-${idx}`} className="rounded-xl border border-rose-200 bg-rose-50/60 p-5">
                <div className="flex flex-wrap items-center gap-2 text-sm">
                  <span className="rounded-lg bg-rose-600 px-2.5 py-0.5 text-xs font-bold text-white">Rep {item.rep}</span>
                  <span className="font-semibold text-stone-900">{item.criterion_name}</span>
                </div>
                <p className="mt-2 leading-relaxed text-stone-700">{item.feedback}</p>
                {item.frame != null && (
                  <button type="button" onClick={() => onInspectEvidence(item.frame!, item.criterion_id, item.rep)}
                    className="mt-3 inline-flex items-center gap-1.5 text-sm font-semibold text-rose-800 hover:underline">
                    Show me in the video <ArrowRight className="h-4 w-4" />
                  </button>
                )}
              </div>
            ))}
          </div>
        </section>
      )}

      {results.next_steps.length > 0 && (
        <section>
          <h2 className="font-display text-xl font-bold">What to do next</h2>
          <ol className="mt-3 space-y-4">
            {results.next_steps.map((step, i) => (
              <li key={i} className="flex gap-3.5">
                <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-ink text-xs font-bold text-white">{i + 1}</span>
                <span className="text-stone-700">{step}</span>
              </li>
            ))}
          </ol>
        </section>
      )}
      <p className="text-xs text-stone-400">{results.narrative_origin === 'llm' ? 'Written by an AI model and checked against the measurements.' : 'Written from templates grounded in the measurements.'}</p>
    </div>
  )
}
