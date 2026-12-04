import type { OverlayData, OverlayFrame, OverlayPointTuple, RepInfo } from '../types'

export interface OverlayLayers {
  skeleton: boolean
  barPath: boolean
  depthRef: boolean
  midfootPlumb: boolean
  angles: boolean
}

const SKELETON_SEGMENTS: Array<[string, string]> = [
  ['shoulder', 'hip'],
  ['hip', 'knee'],
  ['knee', 'ankle'],
  ['ankle', 'heel'],
  ['heel', 'toe'],
  ['ankle', 'toe'],
  ['shoulder', 'elbow'],
  ['elbow', 'wrist'],
  ['ear', 'nose'],
]

function getPt(
  frame: OverlayFrame,
  name: string,
  w: number,
  h: number,
  ox: number,
  oy: number,
): { x: number; y: number; conf: number; status: string } | null {
  const raw = frame[name] as OverlayPointTuple | undefined
  if (!raw || raw[0] === null || raw[1] === null || raw[3] === 'missing') return null
  return {
    x: ox + raw[0] * w,
    y: oy + raw[1] * h,
    conf: raw[2],
    status: raw[3],
  }
}

export function drawOverlayFrame(
  ctx: CanvasRenderingContext2D,
  canvasWidth: number,
  canvasHeight: number,
  videoRect: { x: number; y: number; width: number; height: number },
  overlay: OverlayData,
  frameIndex: number,
  layers: OverlayLayers,
  activeRep: RepInfo | null,
  highlightedCriterion: string | null,
): void {
  ctx.clearRect(0, 0, canvasWidth, canvasHeight)
  const frame = overlay.frames[frameIndex]
  if (!frame) return

  const { x: ox, y: oy, width: vw, height: vh } = videoRect

  // Determine current rep containing this frame
  const currentRep =
    activeRep ||
    overlay.reps.find((r) => frameIndex >= r.start_frame && frameIndex <= r.end_frame) ||
    null

  // 1. Midfoot vertical plumb line + bar offset bracket
  const mf = getPt(frame, 'midfoot', vw, vh, ox, oy)
  const barRaw = frame.bar
  const barPt =
    barRaw && barRaw[0] !== null && barRaw[1] !== null && barRaw[3] !== 'gap'
      ? { x: ox + barRaw[0] * vw, y: oy + barRaw[1] * vh, conf: barRaw[2], status: barRaw[3] }
      : null

  const nearBottom = currentRep ? Math.abs(frameIndex - currentRep.bottom_frame) <= 5 : false
  const showMidfoot = layers.midfootPlumb || highlightedCriterion === 'SQ-BAR-MIDFOOT'

  if (showMidfoot && mf) {
    ctx.save()
    ctx.strokeStyle = 'rgba(245, 158, 11, 0.55)'
    ctx.lineWidth = 1.5
    ctx.setLineDash([5, 5])
    ctx.beginPath()
    ctx.moveTo(mf.x, oy + vh * 0.12)
    ctx.lineTo(mf.x, mf.y + 12)
    ctx.stroke()

    ctx.fillStyle = 'rgba(15, 23, 42, 0.85)'
    ctx.fillRect(mf.x - 42, mf.y + 14, 84, 18)
    ctx.font = '600 10px "JetBrains Mono", monospace'
    ctx.fillStyle = '#FBBF24'
    ctx.textAlign = 'center'
    ctx.fillText('MIDFOOT (est)', mf.x, mf.y + 26)

    if (barPt) {
      ctx.setLineDash([])
      ctx.strokeStyle = '#F59E0B'
      ctx.lineWidth = 2
      ctx.beginPath()
      ctx.moveTo(mf.x, barPt.y)
      ctx.lineTo(barPt.x, barPt.y)
      ctx.stroke()
    }
    ctx.restore()
  }

  // 2. Depth Reference Line at bottom frame or when SQ-DEPTH highlighted
  const hipPt = getPt(frame, 'hip', vw, vh, ox, oy)
  const kneePt = getPt(frame, 'knee', vw, vh, ox, oy)
  const showDepth = (layers.depthRef && nearBottom) || highlightedCriterion === 'SQ-DEPTH'

  if (showDepth && kneePt) {
    ctx.save()
    const lineLeft = Math.max(ox + 16, kneePt.x - vw * 0.22)
    const lineRight = Math.min(ox + vw - 16, kneePt.x + vw * 0.16)
    const meetsDepth = hipPt ? hipPt.y > kneePt.y : false
    const lineColor = hipPt ? (meetsDepth ? '#10B981' : '#F43F5E') : '#38BDF8'

    ctx.strokeStyle = lineColor
    ctx.lineWidth = 2
    ctx.setLineDash([7, 4])
    ctx.beginPath()
    ctx.moveTo(lineLeft, kneePt.y)
    ctx.lineTo(lineRight, kneePt.y)
    ctx.stroke()

    ctx.setLineDash([])
    ctx.fillStyle = 'rgba(8, 12, 20, 0.86)'
    ctx.fillRect(lineLeft, kneePt.y - 22, 166, 18)
    ctx.font = '600 10px "JetBrains Mono", monospace'
    ctx.fillStyle = lineColor
    ctx.textAlign = 'left'
    ctx.fillText('PATELLA TOP (APPROX)', lineLeft + 6, kneePt.y - 9)

    if (hipPt) {
      ctx.strokeStyle = lineColor
      ctx.lineWidth = 2
      ctx.beginPath()
      ctx.moveTo(hipPt.x, kneePt.y)
      ctx.lineTo(hipPt.x, hipPt.y)
      ctx.stroke()
    }
    ctx.restore()
  }

  // 3. Barbell path trail (from rep start or recent 45 frames)
  if (layers.barPath) {
    const trailStart = currentRep ? currentRep.start_frame : Math.max(0, frameIndex - 45)
    ctx.save()
    ctx.lineWidth = 2.5
    ctx.lineCap = 'round'
    ctx.lineJoin = 'round'

    let penDown = false
    let prevStatus = 'observed'
    ctx.beginPath()
    for (let k = trailStart; k <= frameIndex; k++) {
      const fr = overlay.frames[k]
      const b = fr?.bar
      if (!b || b[0] === null || b[1] === null || b[3] === 'gap') {
        if (penDown) {
          ctx.stroke()
          ctx.beginPath()
          penDown = false
        }
        continue
      }
      const bx = ox + b[0] * vw
      const by = oy + b[1] * vh
      if (!penDown) {
        ctx.strokeStyle = b[3] === 'estimated' ? 'rgba(245, 158, 11, 0.55)' : 'rgba(245, 158, 11, 0.92)'
        ctx.setLineDash(b[3] === 'estimated' ? [4, 4] : [])
        ctx.moveTo(bx, by)
        penDown = true
        prevStatus = b[3]
      } else {
        if (b[3] !== prevStatus) {
          ctx.stroke()
          ctx.beginPath()
          ctx.strokeStyle = b[3] === 'estimated' ? 'rgba(245, 158, 11, 0.55)' : 'rgba(245, 158, 11, 0.92)'
          ctx.setLineDash(b[3] === 'estimated' ? [4, 4] : [])
          const prevFr = overlay.frames[k - 1]?.bar
          if (prevFr && prevFr[0] !== null && prevFr[1] !== null) {
            ctx.moveTo(ox + prevFr[0] * vw, oy + prevFr[1] * vh)
          }
          prevStatus = b[3]
        }
        ctx.lineTo(bx, by)
      }
    }
    if (penDown) ctx.stroke()
    ctx.restore()

    // Current bar point
    if (barPt) {
      ctx.save()
      ctx.beginPath()
      ctx.arc(barPt.x, barPt.y, 11, 0, Math.PI * 2)
      ctx.fillStyle = 'rgba(245, 158, 11, 0.2)'
      ctx.fill()
      ctx.lineWidth = 2
      ctx.strokeStyle = '#F59E0B'
      if (barPt.status === 'estimated') ctx.setLineDash([3, 3])
      ctx.stroke()

      ctx.setLineDash([])
      ctx.beginPath()
      ctx.arc(barPt.x, barPt.y, 4, 0, Math.PI * 2)
      ctx.fillStyle = barPt.status === 'observed' ? '#FBBF24' : '#080C14'
      ctx.fill()
      ctx.strokeStyle = '#FBBF24'
      ctx.lineWidth = 1.5
      ctx.stroke()
      ctx.restore()
    } else {
      // Explicit "BAR UNTRACKED" badge on video when bar gap occurs
      ctx.save()
      ctx.fillStyle = 'rgba(244, 63, 94, 0.85)'
      ctx.fillRect(ox + vw - 142, oy + 14, 128, 22)
      ctx.font = '600 10px "JetBrains Mono", monospace'
      ctx.fillStyle = '#FFFFFF'
      ctx.textAlign = 'center'
      ctx.fillText('BAR NOT TRACKED', ox + vw - 78, oy + 29)
      ctx.restore()
    }
  }

  // 4. Skeleton segments & observed/estimated joints
  if (layers.skeleton) {
    ctx.save()
    for (const [aName, bName] of SKELETON_SEGMENTS) {
      const p1 = getPt(frame, aName, vw, vh, ox, oy)
      const p2 = getPt(frame, bName, vw, vh, ox, oy)
      if (!p1 || !p2) continue

      const isEst = p1.status === 'estimated' || p2.status === 'estimated'
      ctx.beginPath()
      ctx.moveTo(p1.x, p1.y)
      ctx.lineTo(p2.x, p2.y)
      ctx.lineWidth = isEst ? 2 : 3
      ctx.strokeStyle = isEst ? 'rgba(245, 158, 11, 0.72)' : 'rgba(34, 211, 238, 0.88)'
      ctx.setLineDash(isEst ? [5, 4] : [])
      ctx.stroke()
    }
    ctx.restore()

    // Draw joints
    const jointNames = ['shoulder', 'hip', 'knee', 'ankle', 'heel', 'toe', 'midfoot', 'elbow', 'wrist']
    for (const jName of jointNames) {
      const pt = getPt(frame, jName, vw, vh, ox, oy)
      if (!pt) continue
      const isMid = jName === 'midfoot'
      const radius = isMid ? 4.5 : jName === 'hip' || jName === 'knee' ? 6 : 4.5

      ctx.save()
      ctx.beginPath()
      ctx.arc(pt.x, pt.y, radius, 0, Math.PI * 2)
      if (pt.status === 'observed') {
        ctx.fillStyle = '#22D3EE'
        ctx.fill()
        ctx.lineWidth = 2
        ctx.strokeStyle = '#080C14'
        ctx.stroke()
      } else {
        // Hollow dashed marker for estimated points (FR-AN-05)
        ctx.fillStyle = 'rgba(8, 12, 20, 0.75)'
        ctx.fill()
        ctx.lineWidth = 2
        ctx.strokeStyle = '#F59E0B'
        ctx.setLineDash([3, 2])
        ctx.stroke()
      }
      ctx.restore()
    }
  }

  // 5. Back angle & knee angle visual arc
  if (layers.angles && hipPt) {
    const shPt = getPt(frame, 'shoulder', vw, vh, ox, oy)
    if (shPt) {
      ctx.save()
      ctx.strokeStyle = 'rgba(148, 163, 184, 0.5)'
      ctx.lineWidth = 1.25
      ctx.setLineDash([3, 3])
      ctx.beginPath()
      ctx.moveTo(hipPt.x - 42, hipPt.y)
      ctx.lineTo(hipPt.x + 56, hipPt.y)
      ctx.stroke()
      ctx.restore()
    }
  }

  // 6. Rep badge top-left
  if (currentRep) {
    ctx.save()
    const isBot = Math.abs(frameIndex - currentRep.bottom_frame) <= 2
    ctx.fillStyle = isBot ? 'rgba(16, 185, 129, 0.9)' : 'rgba(15, 23, 42, 0.84)'
    ctx.strokeStyle = isBot ? '#34D399' : 'rgba(56, 189, 248, 0.45)'
    ctx.lineWidth = 1
    ctx.beginPath()
    ctx.roundRect(ox + 14, oy + 14, isBot ? 154 : 84, 24, 6)
    ctx.fill()
    ctx.stroke()

    ctx.font = '600 11px "JetBrains Mono", monospace'
    ctx.fillStyle = '#F8FAFC'
    ctx.textAlign = 'left'
    ctx.fillText(isBot ? `REP ${currentRep.rep} • BOTTOM` : `REP ${currentRep.rep}`, ox + 22, oy + 30)
    ctx.restore()
  }
}
