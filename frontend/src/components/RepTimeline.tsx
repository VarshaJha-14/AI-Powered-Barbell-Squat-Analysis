import { Diamond } from 'lucide-react'
import type { RepInfo } from '../types'

interface RepTimelineProps {
  reps: RepInfo[]
  frameCount: number
  fps: number
  currentFrame: number
  selectedRep: number | null
  onSeekFrame: (frame: number, criterion?: string | null) => void
  onSelectRep: (repNum: number) => void
}

export function RepTimeline({
  reps,
  frameCount,
  fps,
  currentFrame,
  selectedRep,
  onSeekFrame,
  onSelectRep,
}: RepTimelineProps) {
  const total = Math.max(1, frameCount - 1)
  const pct = (f: number) => `${Math.max(0, Math.min(100, (f / total) * 100))}%`

  return (
    <div className="rounded-xl border border-stone-200 bg-white p-5 shadow-lg">
      <div className="mb-2.5 flex flex-wrap items-center justify-between gap-2">
        <span className="font-display text-[13px] font-semibold tracking-normal text-stone-700">
          Reps
        </span>
        <div className="flex flex-wrap items-center gap-1.5">
          {reps.map((r) => (
            <button
              key={r.rep}
              type="button"
              onClick={() => {
                onSelectRep(r.rep)
                onSeekFrame(r.bottom_frame, 'SQ-DEPTH')
              }}
              className={`inline-flex items-center gap-1 rounded-lg border px-2.5 py-1 font-mono-tech text-xs transition ${
                selectedRep === r.rep
                  ? 'border-acc-600 bg-acc-600/20 text-acc-700'
                  : 'border-stone-200 bg-stone-50 text-stone-700 hover:border-stone-400'
              }`}
            >
              <span>Rep {r.rep}</span>
              <span className="text-stone-500">•</span>
              <span className="text-emerald-700">{(r.bottom_frame / fps).toFixed(2)}s</span>
            </button>
          ))}
        </div>
      </div>

      {/* Scrubbing Track */}
      <div
        role="slider"
        tabIndex={0}
        aria-label="Video frame scrubber"
        aria-valuemin={0}
        aria-valuemax={total}
        aria-valuenow={currentFrame}
        onClick={(e) => {
          const rect = e.currentTarget.getBoundingClientRect()
          const frac = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width))
          onSeekFrame(Math.round(frac * total))
        }}
        className="relative h-9 cursor-pointer overflow-hidden rounded-xl border border-stone-200 bg-stone-50"
      >
        {/* Rep spans */}
        {reps.map((r) => {
          const left = (r.start_frame / total) * 100
          const width = ((r.end_frame - r.start_frame) / total) * 100
          const isSel = selectedRep === r.rep
          return (
            <div
              key={r.rep}
              style={{ left: `${left}%`, width: `${Math.max(1.5, width)}%` }}
              className={`absolute inset-y-1 rounded-md border transition ${
                isSel
                  ? 'border-acc-600/70 bg-acc-600/20'
                  : 'border-stone-200 bg-stone-100 hover:bg-stone-100'
              }`}
              title={`Rep ${r.rep}: ${r.timestamps_s.start}s – ${r.timestamps_s.end}s`}
            >
              <span className="ml-1.5 font-mono-tech text-xs font-semibold text-stone-700">
                R{r.rep}
              </span>
            </div>
          )
        })}

        {/* Bottom markers */}
        {reps.map((r) => (
          <button
            key={`bot-${r.rep}`}
            type="button"
            onClick={(e) => {
              e.stopPropagation()
              onSelectRep(r.rep)
              onSeekFrame(r.bottom_frame, 'SQ-DEPTH')
            }}
            style={{ left: pct(r.bottom_frame) }}
            className="absolute top-1/2 z-10 -translate-x-1/2 -translate-y-1/2 rounded-full bg-stone-50 p-0.5 text-emerald-700 transition hover:scale-125"
            title={`Rep ${r.rep} bottom (f:${r.bottom_frame})`}
          >
            <Diamond className="h-3.5 w-3.5 fill-emerald-400" />
          </button>
        ))}

        {/* Playhead */}
        <div
          style={{ left: pct(currentFrame) }}
          className="pointer-events-none absolute inset-y-0 z-20 w-0.5 bg-white shadow-[0_0_8px_#fff]"
        />
      </div>
    </div>
  )
}
