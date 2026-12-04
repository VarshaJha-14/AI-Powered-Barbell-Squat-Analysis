import { BookOpen, Plus } from 'lucide-react'

interface NavbarProps {
  skillVersion?: string
  llmActive?: boolean
  onOpenSkill: () => void
  onResetHome?: () => void
  showNewAnalysis?: boolean
}

export function Navbar({ skillVersion, llmActive, onOpenSkill, onResetHome, showNewAnalysis }: NavbarProps) {
  return (
    <header className="sticky top-0 z-40 border-b border-stone-200 bg-paper/90 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-[1280px] items-center justify-between px-5 sm:px-8">
        <button type="button" onClick={onResetHome} className="flex items-center gap-2.5 focus:outline-none">
          <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-ink font-display text-lg font-extrabold text-white">
            N
          </span>
          <span className="font-display text-lg font-bold tracking-tight text-stone-900">
            Novulis <span className="font-medium text-stone-500">Squat Analyzer</span>
          </span>
        </button>

        <div className="flex items-center gap-2">
          <span
            className="mr-2 hidden text-sm text-stone-500 lg:inline"
            title="Pose and bar tracking run on the server; an AI model, if enabled, only ever sees numbers, never video."
          >
            {llmActive ? 'AI-written feedback' : 'Template-written feedback'}
          </span>
          <button
            type="button"
            onClick={onOpenSkill}
            className="inline-flex items-center gap-2 rounded-lg border border-stone-200 bg-white px-4 py-2 text-sm font-medium text-stone-800 transition hover:border-stone-300 hover:bg-stone-50"
          >
            <BookOpen className="h-4 w-4 text-stone-500" />
            <span>How it's graded</span>
            {skillVersion && <span className="hidden text-xs text-stone-400 sm:inline">v{skillVersion.split('+')[0]}</span>}
          </button>
          {showNewAnalysis && onResetHome && (
            <button
              type="button"
              onClick={onResetHome}
              className="inline-flex items-center gap-1.5 rounded-lg bg-ink px-4 py-2 text-sm font-semibold text-white transition hover:bg-stone-700"
            >
              <Plus className="h-4 w-4" />
              <span>New video</span>
            </button>
          )}
        </div>
      </div>
    </header>
  )
}
