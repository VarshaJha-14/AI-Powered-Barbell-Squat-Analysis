import { AlertTriangle, Loader2 } from 'lucide-react'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { deleteJob, fetchOverlay, fetchResults, getVideoUrl, reassessJob } from '../api/client'
import { BiomechanicsCharts } from '../components/BiomechanicsCharts'
import { CapabilityMap } from '../components/CapabilityMap'
import { DisclosurePanel } from '../components/DisclosurePanel'
import { FindingCard } from '../components/FindingCard'
import { RepTimeline } from '../components/RepTimeline'
import { SummaryCard } from '../components/SummaryCard'
import { VideoOverlayPlayer } from '../components/VideoOverlayPlayer'
import type { JobStatus, OverlayData, ResultsEnvelope } from '../types'

interface ResultsPageProps {
  jobStatus: JobStatus
  onDeleted: () => void
}

type ResultsTab = 'overview' | 'findings' | 'capability' | 'disclosures'

export function ResultsPage({ jobStatus, onDeleted }: ResultsPageProps) {
  const [overlay, setOverlay] = useState<OverlayData | null>(null)
  const [results, setResults] = useState<ResultsEnvelope | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const [activeTab, setActiveTab] = useState<ResultsTab>('overview')
  const [selectedRep, setSelectedRep] = useState<number>(1)
  const [findingFilter, setFindingFilter] = useState<'all' | 'assessed' | 'measured' | 'cannot_assess'>('all')
  const [currentFrame, setCurrentFrame] = useState(0)
  const [seekRequest, setSeekRequest] = useState<{
    frame: number
    criterion?: string | null
    nonce: number
  } | null>(null)
  const [reassessing, setReassessing] = useState(false)

  useEffect(() => {
    let active = true
    Promise.all([fetchOverlay(jobStatus.job_id), fetchResults(jobStatus.job_id)])
      .then(([ov, res]) => {
        if (!active) return
        setOverlay(ov)
        setResults(res)
        if (res.reps.length > 0) {
          setSelectedRep(res.reps[0].rep)
          setSeekRequest({ frame: res.reps[0].bottom_frame, criterion: 'SQ-DEPTH', nonce: 1 })
        }
        setLoading(false)
      })
      .catch((err) => {
        if (!active) return
        setError(err instanceof Error ? err.message : 'Failed to load analysis results')
        setLoading(false)
      })
    return () => {
      active = false
    }
  }, [jobStatus.job_id])

  const handleSeekFrame = useCallback((frame: number, criterion?: string | null) => {
    setSeekRequest((prev) => ({
      frame,
      criterion: criterion ?? null,
      nonce: (prev?.nonce ?? 0) + 1,
    }))
  }, [])

  const handleInspectEvidence = useCallback(
    (frame: number, criterionId: string, rep: number) => {
      setSelectedRep(rep)
      handleSeekFrame(frame, criterionId)
    },
    [handleSeekFrame],
  )

  const handleReassess = async () => {
    setReassessing(true)
    try {
      const updated = await reassessJob(jobStatus.job_id)
      setResults(updated)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Re-assessment failed')
    } finally {
      setReassessing(false)
    }
  }

  const handleDelete = async () => {
    await deleteJob(jobStatus.job_id)
    onDeleted()
  }

  const activeRepObj = useMemo(
    () => overlay?.reps.find((r) => r.rep === selectedRep) || null,
    [overlay, selectedRep],
  )

  const filteredFindings = useMemo(() => {
    if (!results) return []
    return results.findings.filter((f) => {
      if (f.rep !== selectedRep) return false
      if (findingFilter === 'assessed') {
        return f.result === 'meets_standard' || f.result === 'does_not_meet_standard'
      }
      if (findingFilter === 'measured') {
        return f.evidence.measurement && f.evidence.measurement.value !== null
      }
      if (findingFilter === 'cannot_assess') {
        return f.result === 'cannot_assess'
      }
      return true
    })
  }, [results, selectedRep, findingFilter])

  if (loading) {
    return (
      <div className="flex items-center justify-center gap-3 px-4 py-32 text-stone-500">
        <Loader2 className="h-5 w-5 animate-spin" /> Loading your results…
      </div>
    )
  }

  if (error || !overlay || !results) {
    return (
      <div className="mx-auto max-w-xl px-4 py-16">
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-6 text-rose-800">{error || 'Results could not be loaded.'}</div>
      </div>
    )
  }

  const TABS: Array<[ResultsTab, string]> = [
    ['overview', 'Summary'],
    ['findings', 'Rep by rep'],
    ['capability', 'Coverage'],
    ['disclosures', 'Method'],
  ]

  const dotFor = (rep: number) => {
    const f = results.findings.find((x) => x.rep === rep && x.criterion_id === 'SQ-DEPTH')
    return f?.result === 'meets_standard' ? 'bg-emerald-500' : f?.result === 'does_not_meet_standard' ? 'bg-rose-500' : 'bg-stone-300'
  }

  return (
    <main className="mx-auto max-w-[1360px] px-5 pb-20 pt-8 sm:px-8">
      <div className="mb-6">
        <p className="text-sm font-medium text-stone-500">{jobStatus.source_filename}</p>
        <h1 className="font-display text-3xl font-extrabold sm:text-4xl">
          {results.reps_detected} {results.reps_detected === 1 ? 'rep' : 'reps'} analyzed
        </h1>
      </div>

      {results.warnings.length > 0 && (
        <div className="mb-6 space-y-2">
          {results.warnings.map((w, i) => (
            <div key={i} className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
              <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-600" />
              <span>{w.message}</span>
            </div>
          ))}
        </div>
      )}

      <div className="grid gap-8 xl:grid-cols-12">
        <div className="space-y-5 xl:col-span-7 xl:sticky xl:top-24 xl:self-start">
          <VideoOverlayPlayer
            videoUrl={getVideoUrl(jobStatus.job_id)}
            overlay={overlay}
            seekRequest={seekRequest}
            activeRep={activeRepObj}
            onFrameChange={setCurrentFrame}
          />
          <RepTimeline
            reps={results.reps}
            frameCount={overlay.frame_count}
            fps={overlay.fps}
            currentFrame={currentFrame}
            selectedRep={selectedRep}
            onSeekFrame={handleSeekFrame}
            onSelectRep={(r) => { setSelectedRep(r); setActiveTab('findings') }}
          />
        </div>

        <div className="xl:col-span-5">
          <div role="tablist" className="mb-6 flex gap-1 overflow-x-auto border-b border-stone-200">
            {TABS.map(([key, label]) => (
              <button
                key={key} type="button" role="tab" aria-selected={activeTab === key}
                onClick={() => setActiveTab(key)}
                className={`-mb-px whitespace-nowrap border-b-2 px-4 py-3 text-[15px] font-semibold transition ${
                  activeTab === key ? 'border-ink text-stone-900' : 'border-transparent text-stone-500 hover:text-stone-800'
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          {activeTab === 'overview' && <SummaryCard results={results} onInspectEvidence={handleInspectEvidence} />}

          {activeTab === 'findings' && (
            <div className="space-y-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div className="flex flex-wrap gap-2">
                  {results.reps.map((r) => (
                    <button
                      key={r.rep} type="button"
                      onClick={() => { setSelectedRep(r.rep); handleSeekFrame(r.bottom_frame, 'SQ-DEPTH') }}
                      className={`inline-flex items-center gap-2 rounded-lg border px-4 py-2 text-sm font-semibold transition ${
                        selectedRep === r.rep ? 'border-ink bg-ink text-white' : 'border-stone-200 bg-white text-stone-700 hover:border-stone-400'
                      }`}
                    >
                      <span className={`h-2 w-2 rounded-full ${dotFor(r.rep)}`} /> Rep {r.rep}
                    </button>
                  ))}
                </div>
                <select
                  value={findingFilter}
                  onChange={(e) => setFindingFilter(e.target.value as typeof findingFilter)}
                  className="rounded-lg border border-stone-200 bg-white px-4 py-2 text-sm text-stone-700 focus:border-acc-500 focus:outline-none"
                  aria-label="Filter findings"
                >
                  <option value="all">Show everything</option>
                  <option value="assessed">Pass / fail only</option>
                  <option value="measured">Has a measurement</option>
                  <option value="cannot_assess">Couldn't assess</option>
                </select>
              </div>

              {activeRepObj && (
                <p className="text-sm text-stone-500">
                  Rep {activeRepObj.rep} runs from {activeRepObj.timestamps_s.start.toFixed(1)}s to {activeRepObj.timestamps_s.end.toFixed(1)}s, hitting the bottom at {activeRepObj.timestamps_s.bottom.toFixed(1)}s.
                </p>
              )}

              <div className="space-y-4">
                {filteredFindings.map((f) => (
                  <FindingCard key={`${f.rep}-${f.criterion_id}`} finding={f} onInspectEvidence={handleInspectEvidence} />
                ))}
                {filteredFindings.length === 0 && <p className="py-8 text-center text-stone-500">Nothing matches this filter.</p>}
              </div>
            </div>
          )}

          {activeTab === 'capability' && <CapabilityMap entries={results.capability_map} />}

          {activeTab === 'disclosures' && (
            <DisclosurePanel results={results} onReassess={handleReassess} onDeleteJob={handleDelete} reassessing={reassessing} />
          )}
        </div>
      </div>

      <div className="mt-10">
        <BiomechanicsCharts overlay={overlay} currentFrame={currentFrame} onSeekFrame={handleSeekFrame} />
      </div>
    </main>
  )
}
