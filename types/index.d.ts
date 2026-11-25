export type Status = 'have' | 'partial' | 'missing'

export type Evidence = { source: string; ref: string; text: string }

export type Requirement = {
  id: string
  requirement: string
  quote: string
  weight: 'required' | 'preferred'
  category: string
  ai_status: Status
  status: Status
  evidence: Evidence[]
  reasoning: string
  proposed_wording: string | null
  /** Claude's original wording, kept the first time the user edits it. */
  ai_proposed_wording?: string | null
  note: string
  /** Canonical skill name (apply_mod/skill_taxonomy.json), so one skill shows once across jobs. */
  skill?: string
  skill_category?: string
}

export type Blocker = { type: string; quote: string; note: string }

export type Checklist = {
  schema: string
  job: {
    id: string
    company: string
    title: string
    url: string
    source?: string
    location?: string
    work_model?: string
    employment_type?: string
    compensation?: string | null
    duplicate_note?: string | null
  }
  summary: string
  blockers: Blocker[]
  requirements: Requirement[]
  analyzed_at?: string
}

/** One job folder that has a checklist, as the job list shows it. */
export type JobRow = {
  id: string
  company: string
  title: string
  url: string
  mtimeMs: number
  have: number
  partial: number
  missing: number
}

export type ApplyState =
  | 'preparing'
  | 'ready'
  | 'approved'
  | 'in_progress'
  | 'needs_you'
  | 'submitted'
  | 'failed'

/** One thing a job waits on: a question to answer or a task only the user can do. */
export type NeedItem = {
  id: string
  type: 'question' | 'task'
  text: string
  /** Multiple-choice answers; none means free text. */
  options?: string[]
  /** Same key in several jobs = the same question: answer once. */
  key?: string
  answer?: string | null
  done?: boolean
}

/** A skill merged across jobs, for one review. */
export type SkillGroup = {
  key: string
  /** Canonical skill name. */
  text: string
  /** Classification, e.g. "Cloud & platforms". */
  category: string
  status: Status
  /** Highest weight any job gives this skill. */
  importance: 'required' | 'preferred'
  /** How many distinct jobs list it as required. */
  requiredIn: number
  /** The user's own earlier notes on member requirements (read-only here; each tagged with its job). */
  userNotes: { company: string; requirement: string; note: string }[]
  /** What the analysis found (evidence for have, reasons for partial/missing); shown prefilled, saved only on press. */
  draft: string
  /** Evidence cited by the jobs that matched it (deduplicated). */
  evidence: Evidence[]
  counts: { have: number; partial: number; missing: number }
  reviewed: boolean
  members: { job: string; company: string; req: string; requirement: string; status: Status; weight: 'required' | 'preferred' }[]
}

/** `_applications/<id>/state.json` — see apply_mod/STATE.md. */
export type JobState = {
  schema: string
  state: ApplyState
  needs: string | null
  /** Structured version of `needs`: questions and tasks the pane can answer. */
  items?: NeedItem[]
  apply_url?: string | null
  updated_at: string
  history: { at: string; state: string; note: string }[]
}

declare module 'claude-code' {
  interface PluginState {
    apply: {
      jobs: Shaped<JobRow[]>
      selected: string | null
      checklist: Shaped<Checklist | null>
      pending: Shaped<string[]>
      /** Job id → its state.json, for jobs that have one. */
      states: Shaped<Record<string, JobState>>
      /** Job whose Apply button was pressed once and awaits the confirm press. */
      confirming: string | null
      view: 'todo' | 'jobs' | 'skills'
      /** True once <workspace>/apply_mod/config.json exists (written by /apply setup). */
      ready: boolean
      skills: Shaped<SkillGroup[]>
      /** Skills view: only open jobs, or every analyzed job. */
      skillScope: 'open' | 'all'
      /** Skills view category filter ('' = all). */
      skillCat: string
    }
  }
}
