export function mediaTimeToFrame(mediaTime: number, fps: number, frameCount: number): number {
  const idx = Math.round(mediaTime * fps)
  return Math.max(0, Math.min(frameCount - 1, idx))
}

export function frameToMediaTime(frame: number, fps: number): number {
  return Math.max(0, frame / fps)
}

export function formatTime(seconds: number): string {
  if (!Number.isFinite(seconds) || seconds < 0) return '0.00s'
  return `${seconds.toFixed(2)}s`
}
