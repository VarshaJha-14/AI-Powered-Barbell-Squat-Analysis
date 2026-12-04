import { BookOpen, CheckCircle2, EyeOff, HelpCircle, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { fetchSkill } from '../api/client'
import type { SkillDocument } from '../types'

interface SkillInspectorModalProps {
  open: boolean
  onClose: () => void
}

export function SkillInspectorModal({ open, onClose }: SkillInspectorModalProps) {
  const [skill, setSkill] = useState<SkillDocument | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [filter, setFilter] = useState<'all' | 'assessable' | 'proxy_only' | 'not_assessable_side_view'>('all')

  useEffect(() => {
    if (!open) return
    fetchSkill()
      .then(setSkill)
      .catch((e) => setError(e.message))
  }, [open])

  if (!open) return null

  const filteredCriteria =
    skill?.criteria.filter((c) => (filter === 'all' ? true : c.assessability === filter)) ?? []

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-ink/75 p-5 backdrop-blur-sm">
      <div className="flex max-h-[88vh] w-full max-w-4xl flex-col overflow-hidden rounded-xl border border-stone-200 bg-ink shadow-2xl">
        <div className="flex items-center justify-between border-b border-stone-200 px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-acc-600/15 text-acc-600">
              <BookOpen className="h-5 w-5" />
            </div>
            <div>
              <h2 className="font-display text-lg font-bold text-stone-900">
                Document-Derived Assessment Skill
              </h2>
              {skill && (
                <p className="font-mono-tech text-[13px] text-stone-500">
                  {skill.standard_name} • v{skill.full_version} • {skill.criteria.length} criteria
                </p>
              )}
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-stone-500 transition hover:bg-stone-100 hover:text-stone-900"
            aria-label="Close skill inspector"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <div className="border-b border-stone-200 bg-stone-50 px-6 py-3">
          <div className="flex flex-wrap items-center gap-2">
            {(
              [
                ['all', 'All Criteria'],
                ['assessable', 'Assessable (Side View)'],
                ['proxy_only', 'Proxy Only'],
                ['not_assessable_side_view', 'Not Assessable (Side View)'],
              ] as const
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setFilter(key)}
                className={`rounded-lg px-3 py-1.5 text-[13px] font-medium transition ${
                  filter === key
                    ? 'bg-acc-600 text-white'
                    : 'bg-stone-100 text-stone-700 hover:bg-stone-300'
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-6">
          {error && (
            <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-5 text-sm text-rose-700">
              {error}
            </div>
          )}

          {!skill && !error && (
            <div className="py-12 text-center text-sm text-stone-500">Loading skill YAML...</div>
          )}

          {skill && (
            <div className="space-y-4">
              {filteredCriteria.map((c) => (
                <div
                  key={c.id}
                  className="rounded-xl border border-stone-200 bg-stone-50 p-4"
                >
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="font-mono-tech text-[13px] font-bold text-acc-600">
                          {c.id}
                        </span>
                        <h3 className="font-display text-sm font-semibold text-stone-900">
                          {c.name}
                        </h3>
                      </div>
                      <p className="mt-1 text-[13px] text-stone-700">{c.statement}</p>
                    </div>

                    <div className="flex flex-wrap items-center gap-1.5">
                      <span
                        className={`inline-flex items-center gap-1 rounded-lg px-2.5 py-0.5 text-xs font-medium ${
                          c.assessability === 'assessable'
                            ? 'bg-emerald-500/15 text-emerald-700'
                            : c.assessability === 'proxy_only'
                            ? 'bg-amber-500/15 text-amber-700'
                            : 'bg-stone-300/70 text-stone-700'
                        }`}
                      >
                        {c.assessability === 'assessable' ? (
                          <CheckCircle2 className="h-3 w-3" />
                        ) : c.assessability === 'proxy_only' ? (
                          <HelpCircle className="h-3 w-3" />
                        ) : (
                          <EyeOff className="h-3 w-3" />
                        )}
                        {c.evaluation_mode}
                      </span>
                      <span className="rounded-lg border border-stone-200 bg-stone-100 px-2 py-0.5 font-mono-tech text-xs text-stone-700">
                        Ref p.{c.source.reference_pages.join(', p.')}
                      </span>
                    </div>
                  </div>

                  <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 border-t border-stone-200 pt-2 text-xs text-stone-500">
                    <span>{c.assessability_reason}</span>
                    {c.tolerance ? (
                      <span className="font-mono-tech text-emerald-700">
                        Tolerance: {String(c.tolerance.value)} ({String(c.tolerance.tolerance_source)})
                      </span>
                    ) : (
                      <span className="font-mono-tech text-stone-500">No numeric tolerance in doc</span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="border-t border-stone-200 bg-stone-50 px-6 py-3 text-xs text-stone-500">
          Skill file: <code className="font-mono-tech text-acc-700">backend/skill/squat_skill.yaml</code> — editing rules or tolerances here updates the next assessment or Re-assess run with zero code changes.
        </div>
      </div>
    </div>
  )
}
