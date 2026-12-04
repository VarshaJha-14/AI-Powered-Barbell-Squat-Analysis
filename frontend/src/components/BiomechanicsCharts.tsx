import { Activity } from 'lucide-react'
import type { OverlayData } from '../types'

interface BiomechanicsChartsProps {
  overlay: OverlayData
  currentFrame: number
  onSeekFrame: (frame: number) => void
}

function buildPolyline(
  values: (number | null)[],
  w: number,
  h: number,
  minV: number,
  maxV: number,
): string[] {
  const n = Math.max(1, values.length - 1)
  const segments: string[] = []
  let current: string[] = []
  const range = Math.max(1e-4, maxV - minV)

  values.forEach((v, i) => {
    if (v === null || !Number.isFinite(v)) {
      if (current.length > 1) segments.push(current.join(' '))
      current = []
      return
    }
    const x = (i / n) * w
    const y = h - ((v - minV) / range) * (h - 12) - 6
    current.push(`${x.toFixed(1)},${y.toFixed(1)}`)
  })
  if (current.length > 1) segments.push(current.join(' '))
  return segments
}

export function BiomechanicsCharts({ overlay, currentFrame, onSeekFrame }: BiomechanicsChartsProps) {
  const { hip_vs_knee_norm, back_angle_deg, bar_offset_foot_lengths } = overlay.series
  const n = Math.max(1, overlay.frame_count - 1)
  const w = 640
  const h = 84
  const cursorX = (currentFrame / n) * w

  const handleSvgClick = (e: React.MouseEvent<SVGSVGElement>) => {
    const rect = e.currentTarget.getBoundingClientRect()
    const frac = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width))
    onSeekFrame(Math.round(frac * n))
  }

  // Depth chart bounds
  const depthVals = hip_vs_knee_norm.filter((v): v is number => v !== null)
  const dMin = Math.min(-0.8, ...(depthVals.length ? depthVals : [-0.8]))
  const dMax = Math.max(0.35, ...(depthVals.length ? depthVals : [0.35]))
  const depthZeroY = h - ((0 - dMin) / Math.max(1e-4, dMax - dMin)) * (h - 12) - 6
  const depthLines = buildPolyline(hip_vs_knee_norm, w, h, dMin, dMax)

  // Back angle bounds
  const backLines = buildPolyline(back_angle_deg, w, h, 20, 95)
  const deg45Y = h - ((45 - 20) / 75) * (h - 12) - 6

  // Bar offset bounds
  const barLines = buildPolyline(bar_offset_foot_lengths, w, h, -0.8, 0.8)
  const barZeroY = h - ((0 - -0.8) / 1.6) * (h - 12) - 6

  return (
    <div className="rounded-xl border border-stone-200 bg-white p-5 shadow-lg">
      <div className="mb-3 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Activity className="h-4 w-4 text-acc-600" />
          <h3 className="font-display text-[13px] font-semibold tracking-normal text-stone-700">
            Motion traces
          </h3>
        </div>
        <span className="text-xs text-stone-500">Click a trace to jump to that moment</span>
      </div>

      <div className="grid gap-3 md:grid-cols-3">
        {/* 1. Hip Depth vs Patella Top */}
        <div className="rounded-xl border border-stone-200 bg-stone-50 p-3">
          <div className="mb-1 flex items-center justify-between text-xs">
            <span className="font-medium text-stone-900">Hip Depth vs. Knee</span>
            <span className="font-mono-tech text-emerald-700">
              {hip_vs_knee_norm[currentFrame] != null
                ? `${hip_vs_knee_norm[currentFrame]! > 0 ? '+' : ''}${hip_vs_knee_norm[currentFrame]!.toFixed(2)}`
                : 'n/a'}
            </span>
          </div>
          <svg viewBox={`0 0 ${w} ${h}`} onClick={handleSvgClick} className="h-20 w-full cursor-crosshair">
            <line x1={0} y1={depthZeroY} x2={w} y2={depthZeroY} stroke="#10B981" strokeDasharray="6 4" strokeOpacity={0.5} />
            {depthLines.map((pts, idx) => (
              <polyline key={idx} fill="none" stroke="#22D3EE" strokeWidth={3} points={pts} />
            ))}
            <line x1={cursorX} y1={0} x2={cursorX} y2={h} stroke="#F8FAFC" strokeWidth={2} strokeOpacity={0.8} />
          </svg>
          <div className="mt-1 flex justify-between text-xs text-stone-500">
            <span>Dashed: 0.00 patella level</span>
            <span>&gt; 0 = below parallel</span>
          </div>
        </div>

        {/* 2. Back Angle */}
        <div className="rounded-xl border border-stone-200 bg-stone-50 p-3">
          <div className="mb-1 flex items-center justify-between text-xs">
            <span className="font-medium text-stone-900">Back Angle (vs. Floor)</span>
            <span className="font-mono-tech text-acc-600">
              {back_angle_deg[currentFrame] != null ? `${back_angle_deg[currentFrame]!.toFixed(1)}°` : 'n/a'}
            </span>
          </div>
          <svg viewBox={`0 0 ${w} ${h}`} onClick={handleSvgClick} className="h-20 w-full cursor-crosshair">
            <line x1={0} y1={deg45Y} x2={w} y2={deg45Y} stroke="#94A3B8" strokeDasharray="5 5" strokeOpacity={0.4} />
            {backLines.map((pts, idx) => (
              <polyline key={idx} fill="none" stroke="#38BDF8" strokeWidth={3} points={pts} />
            ))}
            <line x1={cursorX} y1={0} x2={cursorX} y2={h} stroke="#F8FAFC" strokeWidth={2} strokeOpacity={0.8} />
          </svg>
          <div className="mt-1 flex justify-between text-xs text-stone-500">
            <span>Dashed: ~45° context (Ref p.22)</span>
            <span>90° = upright</span>
          </div>
        </div>

        {/* 3. Bar Offset from Midfoot */}
        <div className="rounded-xl border border-stone-200 bg-stone-50 p-3">
          <div className="mb-1 flex items-center justify-between text-xs">
            <span className="font-medium text-stone-900">Bar Offset / Midfoot</span>
            <span className="font-mono-tech text-amber-700">
              {bar_offset_foot_lengths[currentFrame] != null
                ? `${bar_offset_foot_lengths[currentFrame]! > 0 ? '+' : ''}${bar_offset_foot_lengths[currentFrame]!.toFixed(2)} ft`
                : 'n/a'}
            </span>
          </div>
          <svg viewBox={`0 0 ${w} ${h}`} onClick={handleSvgClick} className="h-20 w-full cursor-crosshair">
            <line x1={0} y1={barZeroY} x2={w} y2={barZeroY} stroke="#F59E0B" strokeDasharray="5 5" strokeOpacity={0.45} />
            {barLines.map((pts, idx) => (
              <polyline key={idx} fill="none" stroke="#F59E0B" strokeWidth={3} points={pts} />
            ))}
            <line x1={cursorX} y1={0} x2={cursorX} y2={h} stroke="#F8FAFC" strokeWidth={2} strokeOpacity={0.8} />
          </svg>
          <div className="mt-1 flex justify-between text-xs text-stone-500">
            <span>Dashed: 0.00 over midfoot</span>
            <span>+ forward / − back</span>
          </div>
        </div>
      </div>
    </div>
  )
}
