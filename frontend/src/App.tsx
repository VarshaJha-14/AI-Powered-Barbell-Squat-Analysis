import { useEffect, useState } from 'react'
import { fetchConfig } from './api/client'
import { Navbar } from './components/Navbar'
import { SkillInspectorModal } from './components/SkillInspectorModal'
import { ProcessingPage } from './pages/ProcessingPage'
import { ResultsPage } from './pages/ResultsPage'
import { UploadPage } from './pages/UploadPage'
import type { JobStatus, PublicConfig } from './types'

export function App() {
  const [config, setConfig] = useState<PublicConfig | null>(null)
  const [configError, setConfigError] = useState<string | null>(null)
  const [activeJob, setActiveJob] = useState<JobStatus | null>(null)
  const [phase, setPhase] = useState<'upload' | 'processing' | 'results'>('upload')
  const [skillOpen, setSkillOpen] = useState(false)

  useEffect(() => {
    fetchConfig()
      .then(setConfig)
      .catch((err) => setConfigError(err instanceof Error ? err.message : 'Backend unreachable'))
  }, [])

  const resetToUpload = () => {
    setActiveJob(null)
    setPhase('upload')
  }

  return (
    <div className="min-h-screen bg-paper text-stone-900">
      <Navbar
        skillVersion={config?.skill_version}
        llmActive={config?.llm_active}
        onOpenSkill={() => setSkillOpen(true)}
        onResetHome={resetToUpload}
        showNewAnalysis={phase !== 'upload'}
      />

      {configError && (
        <div className="mx-auto max-w-xl px-4 py-16">
          <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-6 text-sm text-rose-700">
            <strong>Server Connection Error:</strong> {configError}. Ensure the FastAPI backend is running.
          </div>
        </div>
      )}

      {!config && !configError && (
        <div className="mx-auto max-w-xl px-4 py-20 text-center text-sm text-stone-500">
          Connecting to Novulis Squat Analyzer...
        </div>
      )}

      {config && phase === 'upload' && (
        <UploadPage
          config={config}
          onJobStarted={(job) => {
            setActiveJob(job)
            setPhase('processing')
          }}
        />
      )}

      {config && phase === 'processing' && activeJob && (
        <ProcessingPage
          initialStatus={activeJob}
          onComplete={(doneStatus) => {
            setActiveJob(doneStatus)
            setPhase('results')
          }}
          onRetry={resetToUpload}
        />
      )}

      {config && phase === 'results' && activeJob && (
        <ResultsPage jobStatus={activeJob} onDeleted={resetToUpload} />
      )}

      <SkillInspectorModal open={skillOpen} onClose={() => setSkillOpen(false)} />
    </div>
  )
}

export default App
