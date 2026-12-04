import { RefreshCw, Trash2 } from 'lucide-react'
import type { ResultsEnvelope } from '../types'

interface DisclosurePanelProps {
  results: ResultsEnvelope
  onReassess: () => void
  onDeleteJob: () => void
  reassessing: boolean
}

export function DisclosurePanel({ results, onReassess, onDeleteJob, reassessing }: DisclosurePanelProps) {
  const { disclosures, product_notices } = results
  return (
    <div className="space-y-10">
      <section>
        <h2 className="font-display text-xl font-bold">Read this first</h2>
        <div className="mt-4 space-y-3 rounded-xl border border-amber-200 bg-amber-50 p-6 leading-relaxed text-stone-800">
          {product_notices.map((n) => (
            <p key={n.id}>{n.text}</p>
          ))}
        </div>
      </section>

      <section>
        <h2 className="font-display text-xl font-bold">Limits of a single side camera</h2>
        <ul className="mt-4 space-y-3 text-stone-700">
          {disclosures.approximations.map((item, i) => (
            <li key={i} className="flex gap-3 leading-relaxed">
              <span className="mt-2.5 h-1.5 w-1.5 shrink-0 rounded-full bg-stone-400" />
              <span>{item}</span>
            </li>
          ))}
        </ul>
        {disclosures.mocked.length > 0 && (
          <p className="mt-4 rounded-xl bg-stone-100 p-5 text-stone-700">{disclosures.mocked.join(' ')}</p>
        )}
      </section>

      <section>
        <h2 className="font-display text-xl font-bold">Settings used</h2>
        <p className="mt-2 text-stone-500">Tuning values for the video processing. They are ours, not rules from the reference document.</p>
        <dl className="mt-4 divide-y divide-stone-200 rounded-xl border border-stone-200 bg-white">
          {Object.entries(disclosures.parameters).map(([k, v]) => (
            <div key={k} className="flex items-center justify-between gap-5 px-5 py-3">
              <dt className="text-stone-600">{k.replace(/_/g, ' ')}</dt>
              <dd className="font-mono-tech text-sm font-medium text-stone-900">{String(v)}</dd>
            </div>
          ))}
        </dl>
        <p className="mt-4 text-sm text-stone-500">{disclosures.privacy}</p>
      </section>

      <section>
        <h2 className="font-display text-xl font-bold">Your data</h2>
        <p className="mt-2 text-stone-500">Skill version on this result: v{results.skill_version}</p>
        <div className="mt-4 flex flex-wrap gap-3">
          <button type="button" disabled={reassessing} onClick={onReassess}
            className="inline-flex items-center gap-2 rounded-lg border border-stone-300 bg-white px-4 py-2.5 font-medium text-stone-800 hover:bg-stone-50 disabled:opacity-50">
            <RefreshCw className={`h-4 w-4 ${reassessing ? 'animate-spin' : ''}`} />
            {reassessing ? 'Re-checking…' : 'Re-check with current rules'}
          </button>
          <button type="button" onClick={onDeleteJob}
            className="inline-flex items-center gap-2 rounded-lg border border-rose-200 bg-white px-4 py-2.5 font-medium text-rose-700 hover:bg-rose-50">
            <Trash2 className="h-4 w-4" /> Delete video &amp; results
          </button>
        </div>
      </section>
    </div>
  )
}
