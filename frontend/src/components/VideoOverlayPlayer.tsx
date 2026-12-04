import {
  ChevronLeft,
  ChevronRight,
  Crosshair,
  Eye,
  Gauge,
  Layers,
  Pause,
  Play,
  SkipBack,
} from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { drawOverlayFrame, type OverlayLayers } from '../lib/overlay'
import { formatTime, frameToMediaTime, mediaTimeToFrame } from '../lib/time'
import type { OverlayData, RepInfo } from '../types'

interface VideoOverlayPlayerProps {
  videoUrl: string
  overlay: OverlayData
  seekRequest: { frame: number; criterion?: string | null; nonce: number } | null
  activeRep: RepInfo | null
  onFrameChange: (frameIndex: number) => void
}

function computeContainedVideoRect(
  elWidth: number,
  elHeight: number,
  natWidth: number,
  natHeight: number,
) {
  if (!natWidth || !natHeight || !elWidth || !elHeight) {
    return { x: 0, y: 0, width: elWidth, height: elHeight }
  }
  const elRatio = elWidth / elHeight
  const natRatio = natWidth / natHeight
  if (natRatio > elRatio) {
    const width = elWidth
    const height = elWidth / natRatio
    return { x: 0, y: (elHeight - height) / 2, width, height }
  }
  const height = elHeight
  const width = elHeight * natRatio
  return { x: (elWidth - width) / 2, y: 0, width, height }
}

export function VideoOverlayPlayer({
  videoUrl,
  overlay,
  seekRequest,
  activeRep,
  onFrameChange,
}: VideoOverlayPlayerProps) {
  const videoRef = useRef<HTMLVideoElement | null>(null)
  const canvasRef = useRef<HTMLCanvasElement | null>(null)
  const containerRef = useRef<HTMLDivElement | null>(null)

  const [isPlaying, setIsPlaying] = useState(false)
  const [currentFrame, setCurrentFrame] = useState(0)
  const [speed, setSpeed] = useState<number>(1)
  const [highlightedCriterion, setHighlightedCriterion] = useState<string | null>(null)
  const [layers, setLayers] = useState<OverlayLayers>({
    skeleton: true,
    barPath: true,
    depthRef: true,
    midfootPlumb: true,
    angles: true,
  })

  const renderFrame = useCallback(
    (frameIdx: number) => {
      const video = videoRef.current
      const canvas = canvasRef.current
      if (!video || !canvas) return

      const dpr = window.devicePixelRatio || 1
      const rect = video.getBoundingClientRect()
      const cssW = Math.max(1, Math.round(rect.width))
      const cssH = Math.max(1, Math.round(rect.height))

      if (canvas.width !== Math.round(cssW * dpr) || canvas.height !== Math.round(cssH * dpr)) {
        canvas.width = Math.round(cssW * dpr)
        canvas.height = Math.round(cssH * dpr)
      }

      const ctx = canvas.getContext('2d')
      if (!ctx) return
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0)

      const videoRect = computeContainedVideoRect(
        cssW,
        cssH,
        video.videoWidth || overlay.width,
        video.videoHeight || overlay.height,
      )
      drawOverlayFrame(
        ctx,
        cssW,
        cssH,
        videoRect,
        overlay,
        frameIdx,
        layers,
        activeRep,
        highlightedCriterion,
      )
    },
    [overlay, layers, activeRep, highlightedCriterion],
  )

  // Handle seek requests from findings, timeline, or telemetry charts
  useEffect(() => {
    if (!seekRequest || !videoRef.current) return
    const video = videoRef.current
    video.pause()
    setIsPlaying(false)
    const clamped = Math.max(0, Math.min(overlay.frame_count - 1, seekRequest.frame))
    video.currentTime = frameToMediaTime(clamped, overlay.fps)
    setCurrentFrame(clamped)
    onFrameChange(clamped)
    setHighlightedCriterion(seekRequest.criterion ?? null)
    renderFrame(clamped)
  }, [seekRequest, overlay.fps, overlay.frame_count, onFrameChange, renderFrame])

  // Synchronize overlay on requestVideoFrameCallback (fallback to requestAnimationFrame)
  useEffect(() => {
    const video = videoRef.current
    if (!video) return

    let rvfcId: number | null = null
    let rafId: number | null = null
    let active = true

    const hasRvfc = typeof (video as HTMLVideoElement & { requestVideoFrameCallback?: unknown }).requestVideoFrameCallback === 'function'

    const syncAtTime = (mediaTime: number) => {
      const fIdx = mediaTimeToFrame(mediaTime, overlay.fps, overlay.frame_count)
      setCurrentFrame(fIdx)
      onFrameChange(fIdx)
      renderFrame(fIdx)
    }

    if (hasRvfc) {
      const rvfcVideo = video as HTMLVideoElement & {
        requestVideoFrameCallback: (cb: (now: number, meta: { mediaTime: number }) => void) => number
        cancelVideoFrameCallback: (id: number) => void
      }
      const onVideoFrame = (_now: number, meta: { mediaTime: number }) => {
        if (!active) return
        syncAtTime(meta.mediaTime)
        rvfcId = rvfcVideo.requestVideoFrameCallback(onVideoFrame)
      }
      rvfcId = rvfcVideo.requestVideoFrameCallback(onVideoFrame)

      const onSeeked = () => syncAtTime(video.currentTime)
      video.addEventListener('seeked', onSeeked)
      return () => {
        active = false
        video.removeEventListener('seeked', onSeeked)
        if (rvfcId !== null) rvfcVideo.cancelVideoFrameCallback(rvfcId)
      }
    } else {
      const tick = () => {
        if (!active) return
        syncAtTime(video.currentTime)
        rafId = requestAnimationFrame(tick)
      }
      rafId = requestAnimationFrame(tick)
      return () => {
        active = false
        if (rafId !== null) cancelAnimationFrame(rafId)
      }
    }
  }, [overlay.fps, overlay.frame_count, onFrameChange, renderFrame])

  // Redraw on resize or layer toggle
  useEffect(() => {
    renderFrame(currentFrame)
    const onResize = () => renderFrame(currentFrame)
    window.addEventListener('resize', onResize)
    return () => window.removeEventListener('resize', onResize)
  }, [currentFrame, renderFrame])

  const togglePlay = () => {
    const video = videoRef.current
    if (!video) return
    if (video.paused) {
      setHighlightedCriterion(null)
      video.play()
      setIsPlaying(true)
    } else {
      video.pause()
      setIsPlaying(false)
    }
  }

  const stepFrame = (delta: number) => {
    const video = videoRef.current
    if (!video) return
    video.pause()
    setIsPlaying(false)
    const next = Math.max(0, Math.min(overlay.frame_count - 1, currentFrame + delta))
    video.currentTime = frameToMediaTime(next, overlay.fps)
    setCurrentFrame(next)
    onFrameChange(next)
    renderFrame(next)
  }

  const changeSpeed = (rate: number) => {
    setSpeed(rate)
    if (videoRef.current) videoRef.current.playbackRate = rate
  }

  // Live HUD measurements at currentFrame
  const depthVal = overlay.series.hip_vs_knee_norm[currentFrame]
  const backAng = overlay.series.back_angle_deg[currentFrame]
  const kneeAng = overlay.series.knee_angle_deg[currentFrame]
  const barOff = overlay.series.bar_offset_foot_lengths[currentFrame]

  return (
    <div ref={containerRef} className="overflow-hidden rounded-xl border border-stone-200 bg-ink shadow-2xl">
      {/* Video + Canvas Stage */}
      <div className="relative aspect-video w-full bg-ink">
        <video
          ref={videoRef}
          src={videoUrl}
          playsInline
          preload="auto"
          onEnded={() => setIsPlaying(false)}
          onLoadedData={() => renderFrame(currentFrame)}
          className="h-full w-full object-contain"
        />
        <canvas
          ref={canvasRef}
          onClick={togglePlay}
          className="pointer-events-auto absolute inset-0 h-full w-full cursor-pointer"
        />

        {/* Compact Live Telemetry HUD (bottom-left over video) */}
        <div className="pointer-events-none absolute bottom-3 left-3 flex flex-wrap items-center gap-1.5 rounded-lg border border-stone-200 bg-paper px-2.5 py-1.5 font-mono-tech text-xs text-stone-900 backdrop-blur-sm">
          <span className="text-acc-600">
            f:{currentFrame} ({formatTime(currentFrame / overlay.fps)})
          </span>
          <span className="text-stone-400">|</span>
          <span>
            Depth:{' '}
            <strong className={depthVal != null && depthVal > 0 ? 'text-emerald-700' : 'text-stone-900'}>
              {depthVal != null ? `${depthVal > 0 ? '+' : ''}${depthVal.toFixed(2)}` : 'n/a'}
            </strong>
          </span>
          <span className="text-stone-400">|</span>
          <span>
            Back: <strong>{backAng != null ? `${backAng.toFixed(0)}°` : 'n/a'}</strong>
          </span>
          <span className="text-stone-400">|</span>
          <span>
            Knee: <strong>{kneeAng != null ? `${kneeAng.toFixed(0)}°` : 'n/a'}</strong>
          </span>
          <span className="text-stone-400">|</span>
          <span>
            Bar/Midfoot: <strong>{barOff != null ? `${barOff > 0 ? '+' : ''}${barOff.toFixed(2)}ft` : 'n/a'}</strong>
          </span>
        </div>
      </div>

      {/* Playback & Frame-Step Controls */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-stone-200 bg-white px-4 py-2.5">
        <div className="flex items-center gap-1.5">
          <button
            type="button"
            onClick={togglePlay}
            className="inline-flex h-8 w-8 items-center justify-center rounded-lg bg-acc-600 text-white transition hover:bg-acc-600 focus:outline-none focus:ring-2 focus:ring-acc-600"
            aria-label={isPlaying ? 'Pause' : 'Play'}
          >
            {isPlaying ? <Pause className="h-4 w-4 fill-current" /> : <Play className="h-4 w-4 fill-current" />}
          </button>

          <button
            type="button"
            onClick={() => stepFrame(-currentFrame)}
            className="inline-flex h-8 items-center gap-1 rounded-lg border border-stone-200 bg-stone-50 px-2 text-[13px] text-stone-700 hover:bg-stone-100"
            title="Restart clip"
          >
            <SkipBack className="h-3.5 w-3.5" />
          </button>

          <div className="ml-1 flex items-center rounded-lg border border-stone-200 bg-stone-50">
            <button
              type="button"
              onClick={() => stepFrame(-1)}
              className="inline-flex h-8 items-center gap-0.5 px-2 font-mono-tech text-[13px] text-stone-700 hover:bg-stone-100"
              title="Step back 1 frame"
            >
              <ChevronLeft className="h-3.5 w-3.5" />
              1f
            </button>
            <div className="h-4 w-px bg-stone-300" />
            <button
              type="button"
              onClick={() => stepFrame(1)}
              className="inline-flex h-8 items-center gap-0.5 px-2 font-mono-tech text-[13px] text-stone-700 hover:bg-stone-100"
              title="Step forward 1 frame"
            >
              1f
              <ChevronRight className="h-3.5 w-3.5" />
            </button>
          </div>

          {/* Playback Speed */}
          <div className="ml-1 hidden items-center gap-1 rounded-lg border border-stone-200 bg-stone-50 p-0.5 sm:flex">
            <Gauge className="ml-1.5 h-3.5 w-3.5 text-stone-500" />
            {[0.25, 0.5, 1].map((r) => (
              <button
                key={r}
                type="button"
                onClick={() => changeSpeed(r)}
                className={`rounded-md px-2 py-1 font-mono-tech text-xs transition ${
                  speed === r ? 'bg-stone-300 text-acc-700' : 'text-stone-500 hover:text-stone-900'
                }`}
              >
                {r}x
              </button>
            ))}
          </div>
        </div>

        {/* Overlay Layer Toggles */}
        <div className="flex flex-wrap items-center gap-1.5">
          <Layers className="mr-1 h-3.5 w-3.5 text-stone-500" />
          {(
            [
              ['skeleton', 'Skeleton'],
              ['barPath', 'Bar Path'],
              ['depthRef', 'Depth Line'],
              ['midfootPlumb', 'Midfoot'],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              onClick={() => setLayers((prev) => ({ ...prev, [key]: !prev[key] }))}
              className={`inline-flex items-center gap-1 rounded-md border px-2 py-1 text-xs font-medium transition ${
                layers[key]
                  ? 'border-acc-600/40 bg-acc-600/15 text-acc-700'
                  : 'border-stone-200 bg-stone-50 text-stone-500 hover:text-stone-900'
              }`}
            >
              <Eye className="h-3 w-3" />
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Always-visible Observed vs Estimated Legend (FR-AN-05) */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-stone-200 bg-stone-50 px-4 py-2 text-xs text-stone-500">
        <div className="flex flex-wrap items-center gap-4">
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full bg-acc-600 ring-2 ring-white" />
            <span>Observed landmark</span>
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-2.5 w-2.5 rounded-full border-2 border-dashed border-amber-400 bg-stone-50" />
            <span>Estimated / interpolated / midfoot</span>
          </span>
          <span className="inline-flex items-center gap-1.5">
            <span className="h-0.5 w-4 bg-amber-400" />
            <span>Barbell path</span>
          </span>
          <span className="inline-flex items-center gap-1.5">
            <Crosshair className="h-3 w-3 text-emerald-700" />
            <span>Patella-top depth ref (approx.)</span>
          </span>
        </div>
        <span className="font-mono-tech text-xs text-stone-500">
          Side: {overlay.working_side.toUpperCase()} • Facing: {overlay.facing.toUpperCase()} • {overlay.fps} fps CFR
        </span>
      </div>
    </div>
  )
}
