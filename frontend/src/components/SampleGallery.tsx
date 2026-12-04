import { ArrowRight } from 'lucide-react'
import type { SampleInfo } from '../types'

interface SampleGalleryProps {
  samples: SampleInfo[]
  onRunSample: (sampleId: string) => void
  disabled?: boolean
}

export function SampleGallery({ samples, onRunSample, disabled }: SampleGalleryProps) {
  if (!samples || samples.length === 0) return null
  return (
    <section>
      <div className="mb-4 flex items-end justify-between">
        <div>
          <h2 className="font-display text-xl font-bold">No video handy? Try a sample.</h2>
          <p className="mt-0.5 text-sm text-stone-500">Runs the real pipeline end to end, nothing is pre-baked.</p>
        </div>
      </div>
      <div className="grid gap-5 sm:grid-cols-2">
        {samples.map((s) => (
          <button
            key={s.id}
            type="button"
            disabled={disabled || !s.available}
            onClick={() => onRunSample(s.id)}
            className="card group flex flex-col items-start p-6 text-left transition hover:-translate-y-0.5 hover:border-stone-300 disabled:cursor-not-allowed disabled:opacity-50"
          >
            <span className="rounded-lg bg-stone-100 px-2.5 py-0.5 text-xs font-medium text-stone-600">{s.badge}</span>
            <h3 className="mt-3 text-[17px] font-bold leading-snug text-stone-900">{s.title}</h3>
            <p className="mt-1.5 text-sm leading-relaxed text-stone-500">{s.description}</p>
            <span className="mt-4 inline-flex items-center gap-1.5 text-sm font-semibold text-acc-700">
              Run this sample <ArrowRight className="h-4 w-4 transition group-hover:translate-x-1" />
            </span>
          </button>
        ))}
      </div>
    </section>
  )
}
