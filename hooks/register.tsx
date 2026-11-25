import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register } from 'claude-code'

import type {
  ApplyState,
  Checklist,
  JobRow,
  JobState,
  NeedItem,
  Requirement,
  SkillGroup,
  Status,
} from '../types'

// The workspace this mod serves: the `workspace` option, else the folder the
// session started in. Job folders live under <workspace>/_applications/.
let ROOT = ''
let APPS = ''
let EDITS_LOG = ''
let FACTS = ''
let ANSWERS = ''
function setRoot(root: string): void {
  ROOT = root.replace(/\/+$/, '')
  APPS = `${ROOT}/_applications`
  EDITS_LOG = `${ROOT}/apply_mod/learned/edits.jsonl`
  // The user's own answers, kept across jobs (see apply_mod/USER_FACTS.md).
  FACTS = `${ROOT}/_profile/user_facts.json`
  ANSWERS = `${ROOT}/apply_mod/learned/answers.json`
  TAXONOMY = `${ROOT}/apply_mod/skill_taxonomy.json`
  taxonomyCache = null
}
// Canonical skill names for the Skills view (editable by the user).
let TAXONOMY = ''
// Set when <workspace>/apply_mod/config.json exists (written by /apply setup).
let isConfigured = false
const PANE = 'apply'
const POLL_MS = 4000

const jobs = atom({ plugin: 'apply', key: 'jobs' } as const, [], { shape: 'jobs-1' })
const selected = atom({ plugin: 'apply', key: 'selected' } as const, null)
const checklist = atom({ plugin: 'apply', key: 'checklist' } as const, null, {
  shape: 'checklist-1',
})
const pending = atom({ plugin: 'apply', key: 'pending' } as const, [], { shape: 'pending-1' })
const states = atom({ plugin: 'apply', key: 'states' } as const, {}, { shape: 'states-1' })
const confirming = atom({ plugin: 'apply', key: 'confirming' } as const, null)
const view = atom({ plugin: 'apply', key: 'view' } as const, 'todo')
// True once <workspace>/apply_mod/config.json exists.
const ready = atom({ plugin: 'apply', key: 'ready' } as const, false)
const skills = atom({ plugin: 'apply', key: 'skills' } as const, [], { shape: 'skills-3' })
const skillScope = atom({ plugin: 'apply', key: 'skillScope' } as const, 'open')
const skillCat = atom({ plugin: 'apply', key: 'skillCat' } as const, '')

const STATE_LABEL: Record<ApplyState, string> = {
  preparing: '✍️ Writing documents…',
  ready: '📄 Documents ready',
  approved: '⏳ Approved — starting',
  in_progress: '🤖 Applying in Chrome…',
  needs_you: '✋ Needs you',
  submitted: '✔ Submitted',
  failed: '✖ Failed',
}

const statePath = (id: string) => `${APPS}/${id}/state.json`
let RESUME_PDF = 'Resume.pdf'
let LETTER_PDF = 'Cover_Letter.pdf'

const STATUS_OPTIONS = [
  { value: 'have', label: '✅ Have it' },
  { value: 'partial', label: '🟡 Kind of have it' },
  { value: 'missing', label: "❌ Don't have it" },
] as const

const ICON: Record<Status, string> = { have: '✅', partial: '🟡', missing: '❌' }
const STATUS_ORDER: Record<Status, number> = { have: 0, partial: 1, missing: 2 }
const STATUS_TITLE: Record<Status, string> = {
  have: '✅ I have it',
  partial: '🟡 Kind of have it',
  missing: "❌ Don't have it",
}

const checklistPath = (id: string) => `${APPS}/${id}/checklist.json`

function analysisPrompt(url: string): string {
  return [
    `Analyze this job posting for the Apply pane: ${url}`,
    '',
    `Follow ${ROOT}/apply_mod/ANALYZE.md exactly.`,
  ].join('\n')
}

function preparePrompt(id: string): string {
  return [
    `Prepare the application documents for ${id} (Apply pane).`,
    '',
    `Follow ${ROOT}/apply_mod/TAILOR.md exactly. Job folder: ${APPS}/${id}/`,
  ].join('\n')
}

function applyPrompt(c: Checklist): string {
  return [
    `Apply to ${c.job.company} — ${c.job.title} (${c.job.id}).`,
    'I pressed Apply in the Apply pane: this is my approval to fill and submit this one application.',
    '',
    `Follow ${ROOT}/apply_mod/APPLY.md exactly. Job folder: ${APPS}/${c.job.id}/`,
  ].join('\n')
}

function resumePrompt(id: string): string {
  return [
    `Resume the application for ${id} — I've done what it needed.`,
    'My answers to your questions are in state.json items[].answer (also in apply_mod/learned/answers.json); tasks marked done are done. Use them, do not ask again.',
    '',
    `Follow ${ROOT}/apply_mod/APPLY.md (Resuming). Job folder: ${APPS}/${id}/`,
  ].join('\n')
}

// Submits from a timer: a hook can't submit a prompt while it holds the turn.
function submitSoon($: EngineInterface, text: string): void {
  $.clock.after(50, () => {
    void $.prompt.submit({ text, asUser: true })
  })
}

async function readState($: EngineInterface, id: string): Promise<JobState | null> {
  try {
    return JSON.parse(await $.fs.read(statePath(id))) as JobState
  } catch {
    return null
  }
}

async function writeState(
  $: EngineInterface,
  id: string,
  state: ApplyState,
  note: string,
): Promise<void> {
  const at = new Date().toISOString()
  const old = await readState($, id)
  const next: JobState = {
    schema: 'apply-state/1',
    apply_url: old?.apply_url ?? null,
    ...old,
    state,
    needs: null,
    updated_at: at,
    history: [...(old?.history ?? []), { at, state, note }],
  }
  await $.fs.write(statePath(id), JSON.stringify(next, null, 2) + '\n')
  const stat = await $.fs.stat(statePath(id)).catch(() => undefined)
  if (stat) stateMtime.set(id, stat.mtimeMs)
  await update($, states, all => ({ ...all, [id]: next }))
}

function isUrl(text: string): boolean {
  return /^https?:\/\/\S+$/i.test(text.trim())
}

function counts(reqs: readonly Requirement[]) {
  const by = (s: Status) => reqs.filter(r => r.status === s).length
  return { have: by('have'), partial: by('partial'), missing: by('missing') }
}

function summaryLine(reqs: readonly Requirement[]): string {
  const part = (weight: 'required' | 'preferred') => {
    const list = reqs.filter(r => r.weight === weight)
    if (list.length === 0) return null
    const c = counts(list)
    return `${list.length} ${weight}: ${c.have} ✅ ${c.partial} 🟡 ${c.missing} ❌`
  }
  return [part('required'), part('preferred')].filter(Boolean).join(' · ')
}

async function readChecklist($: EngineInterface, id: string): Promise<Checklist | null> {
  try {
    return JSON.parse(await $.fs.read(checklistPath(id))) as Checklist
  } catch {
    return null
  }
}

// Last-seen mtime per job, so a poll reads only checklists that changed.
// A module variable: a reload just rescans once.
const seen = new Map<string, JobRow>()
let isFirstScan = true

async function scan($: EngineInterface): Promise<void> {
  await loadConfig($)
  const entries = await $.fs.list(APPS).catch(() => [])
  const rows: JobRow[] = []
  const fresh: JobRow[] = []

  for (const entry of entries) {
    if (entry.kind !== 'dir') continue
    const path = checklistPath(entry.name)
    const stat = await $.fs.stat(path).catch(() => undefined)
    if (!stat) continue

    const known = seen.get(entry.name)
    if (known && known.mtimeMs === stat.mtimeMs) {
      rows.push(known)
      continue
    }
    const data = await readChecklist($, entry.name)
    if (!data) continue
    const row: JobRow = {
      id: entry.name,
      company: data.job?.company ?? entry.name,
      title: data.job?.title ?? '',
      url: data.job?.url ?? '',
      mtimeMs: stat.mtimeMs,
      ...counts(data.requirements ?? []),
    }
    if (!known && !isFirstScan) fresh.push(row)
    seen.set(entry.name, row)
    dirtyJobs.add(entry.name)
    rows.push(row)
  }
  isFirstScan = false
  rows.sort((a, b) => b.mtimeMs - a.mtimeMs)
  await scanStates($, rows)

  const before = await read($, jobs)
  const isSame =
    before.length === rows.length &&
    before.every((r, i) => r.id === rows[i]?.id && r.mtimeMs === rows[i]?.mtimeMs)
  if (!isSame) await update($, jobs, () => rows)

  // A job that just appeared: select it, and drop its "analyzing" line.
  const newest = fresh.sort((a, b) => b.mtimeMs - a.mtimeMs)[0]
  if (newest) {
    await update($, pending, list => list.filter(url => !fresh.some(f => f.url === url)))
    await update($, selected, () => newest.id)
    $.ui.toast(`Checklist ready: ${newest.company} — ${newest.title}`)
  }

  await syncSelected($)
  await flushFacts($)
}

// Last-seen mtime per state.json, so a poll rereads only changed ones.
const stateMtime = new Map<string, number>()

async function scanStates($: EngineInterface, rows: readonly JobRow[]): Promise<void> {
  const before = await read($, states)
  const changed: Record<string, JobState | null> = {}
  for (const row of rows) {
    const stat = await $.fs.stat(statePath(row.id)).catch(() => undefined)
    if (!stat) {
      if (before[row.id]) changed[row.id] = null
      continue
    }
    if (stateMtime.get(row.id) === stat.mtimeMs && before[row.id]) continue
    const data = await readState($, row.id)
    stateMtime.set(row.id, stat.mtimeMs)
    if (!data) continue
    const old = before[row.id]
    const isNotable =
      data.state === 'needs_you' || data.state === 'submitted' || data.state === 'failed'
    if (old && old.state !== data.state && isNotable) {
      $.ui.toast(`${row.company}: ${STATE_LABEL[data.state] ?? data.state}`)
    }
    changed[row.id] = data
  }
  if (Object.keys(changed).length === 0) return
  await update($, states, all => {
    const next = { ...all }
    for (const [id, s] of Object.entries(changed)) {
      if (s) next[id] = s
      else delete next[id]
    }
    return next
  })
}

// Keeps the open checklist in step with its file (Claude may rewrite it).
async function syncSelected($: EngineInterface): Promise<void> {
  const id = await read($, selected)
  const current = await read($, checklist)
  if (!id) {
    if (current) await update($, checklist, () => null)
    return
  }
  const row = seen.get(id)
  const loadedAt = current?.job?.id === id ? loadedMtime.get(id) : undefined
  if (current?.job?.id === id && row && loadedAt === row.mtimeMs) return
  const data = await readChecklist($, id)
  if (row) loadedMtime.set(id, row.mtimeMs)
  await update($, checklist, () => data)
}
const loadedMtime = new Map<string, number>()

async function save($: EngineInterface, data: Checklist): Promise<void> {
  await $.fs.write(checklistPath(data.job.id), JSON.stringify(data, null, 2) + '\n')
  const stat = await $.fs.stat(checklistPath(data.job.id)).catch(() => undefined)
  if (stat) {
    loadedMtime.set(data.job.id, stat.mtimeMs)
    const row = seen.get(data.job.id)
    if (row) {
      const updated = { ...row, mtimeMs: stat.mtimeMs, ...counts(data.requirements) }
      seen.set(data.job.id, updated)
      await update($, jobs, list => list.map(r => (r.id === updated.id ? updated : r)))
    }
  }
}

async function patchRequirement(
  $: EngineInterface,
  reqId: string,
  patch: (r: Requirement) => Partial<Requirement>,
): Promise<{ before?: Requirement; after?: Requirement }> {
  let before: Requirement | undefined
  let after: Requirement | undefined
  const next = await update($, checklist, c => {
    if (!c) return c
    return {
      ...c,
      requirements: c.requirements.map(r => {
        if (r.id !== reqId) return r
        before = r
        after = { ...r, ...patch(r) }
        return after
      }),
    }
  })
  if (next) await save($, next)
  return { before, after }
}

// Learning log (SPEC §8): every status change and submitted wording edit.
async function logEdit($: EngineInterface, entry: Record<string, unknown>): Promise<void> {
  const line = JSON.stringify({ at: new Date().toISOString(), ...entry })
  const existing = await $.fs.read(EDITS_LOG).catch(() => '')
  await $.fs.write(EDITS_LOG, existing + line + '\n')
}

// ── User facts: every change the user makes is remembered for later jobs ──

type UserFact = {
  id: string
  job: string
  company: string
  title: string
  requirement_id: string
  requirement: string
  quote: string
  category: string
  weight: string
  ai_status: Status
  status: Status
  note: string
  wording: string | null
  updated_at: string
}
type FactsFile = { schema: string; about: string; facts: UserFact[] }

const FACTS_ABOUT =
  'Written by the Apply pane from your checklist edits; read by ANALYZE, TAILOR and APPLY. See apply_mod/USER_FACTS.md.'

// The quote is posting text, so it survives a re-analysis that renumbers rows.
const quoteKey = (s?: string) => String(s ?? '').toLowerCase().replace(/\s+/g, ' ').trim()

// What the user changed on a row, or null when it is still Claude's answer.
function userChange(r: Requirement): { note: string; wording: string | null } | null {
  const note = (r.note ?? '').trim()
  const isWordingEdited =
    r.ai_proposed_wording !== undefined &&
    (r.proposed_wording ?? '').trim() !== (r.ai_proposed_wording ?? '').trim()
  if (!note && !isWordingEdited && r.status === r.ai_status) return null
  return { note, wording: isWordingEdited ? (r.proposed_wording ?? '').trim() || null : null }
}

async function readFacts($: EngineInterface): Promise<FactsFile> {
  try {
    const data = JSON.parse(await $.fs.read(FACTS)) as FactsFile
    if (Array.isArray(data.facts)) return data
  } catch {
    // No file yet, or unreadable: start fresh.
  }
  return { schema: 'apply-user-facts/1', about: FACTS_ABOUT, facts: [] }
}

/**
 * Upserts the user's changes on checklist `c` into the facts file.
 * With `only`, just those rows, and a row the user put back to Claude's
 * answer loses its fact. Without it (a scan), every changed row, add-only.
 * Returns how many facts were added or changed.
 */
async function syncFacts($: EngineInterface, c: Checklist, only?: ReadonlySet<string>): Promise<number> {
  const file = await readFacts($)
  const facts = [...file.facts]
  let nextNum = facts.reduce((n, f) => Math.max(n, Number(f.id.slice(1)) || 0), 0) + 1
  let changed = 0
  let removed = 0

  for (const r of c.requirements) {
    if (only && !only.has(r.id)) continue
    const at = facts.findIndex(f => f.job === c.job.id && quoteKey(f.quote) === quoteKey(r.quote))
    const change = userChange(r)
    if (!change) {
      if (only && at >= 0) {
        facts.splice(at, 1)
        removed++
      }
      continue
    }
    const body = {
      job: c.job.id,
      company: c.job.company,
      title: c.job.title,
      requirement_id: r.id,
      requirement: r.requirement,
      quote: r.quote,
      category: r.category,
      weight: r.weight,
      ai_status: r.ai_status,
      status: r.status,
      note: change.note,
      wording: change.wording,
    }
    const old = at >= 0 ? facts[at] : undefined
    const isSame = old && (Object.keys(body) as (keyof typeof body)[]).every(k => old[k] === body[k])
    if (isSame) continue
    const fact: UserFact = {
      id: old?.id ?? `U${String(nextNum++).padStart(3, '0')}`,
      ...body,
      updated_at: new Date().toISOString(),
    }
    if (at >= 0) facts[at] = fact
    else facts.push(fact)
    changed++
  }

  if (changed === 0 && removed === 0) return 0
  facts.sort((a, b) => a.id.localeCompare(b.id))
  await $.fs.write(FACTS, JSON.stringify({ ...file, about: FACTS_ABOUT, facts }, null, 2) + '\n')
  return changed
}

// Rows the user edited (typing saves as they go) that still need syncing.
const dirtyRows = new Map<string, Set<string>>()
// Jobs whose checklist was (re)read by a scan: synced add-only.
const dirtyJobs = new Set<string>()

function markRow(jobId: string, reqId: string): void {
  const rows = dirtyRows.get(jobId) ?? new Set<string>()
  rows.add(reqId)
  dirtyRows.set(jobId, rows)
}

async function flushFacts($: EngineInterface): Promise<number> {
  let changed = 0
  for (const [jobId, rows] of [...dirtyRows]) {
    dirtyRows.delete(jobId)
    const c = await readChecklist($, jobId)
    if (c) changed += await syncFacts($, c, rows).catch(() => 0)
  }
  for (const jobId of [...dirtyJobs]) {
    dirtyJobs.delete(jobId)
    const c = await readChecklist($, jobId)
    if (c) await syncFacts($, c).catch(() => 0)
  }
  return changed
}

// After a user action: sync that row now and say it is remembered.
async function remember($: EngineInterface, jobId: string, reqId: string, what: string): Promise<void> {
  markRow(jobId, reqId)
  const changed = await flushFacts($)
  $.ui.toast(changed > 0 ? `${what} — saved to your profile for future jobs` : what)
}


// ── To do: questions and tasks a job waits on (state.json `items`) ──
const isResolved = (i: NeedItem): boolean =>
  i.type === 'task' ? !!i.done : !!(i.answer && i.answer.trim())
const itemsReady = (s?: JobState): boolean =>
  !!s && (s.items?.length ?? 0) > 0 && (s.items ?? []).every(isResolved)

async function saveItems(
  $: EngineInterface,
  id: string,
  mut: (items: NeedItem[]) => NeedItem[],
): Promise<void> {
  const old = await readState($, id)
  if (!old) return
  const next: JobState = { ...old, items: mut(old.items ?? []), updated_at: new Date().toISOString() }
  await $.fs.write(statePath(id), JSON.stringify(next, null, 2) + '\n')
  const stat = await $.fs.stat(statePath(id)).catch(() => undefined)
  if (stat) stateMtime.set(id, stat.mtimeMs)
  await update($, states, all => ({ ...all, [id]: next }))
}

// Answers the user gives are kept for every future job (and read by APPLY).
async function rememberAnswer(
  $: EngineInterface,
  jobId: string,
  item: NeedItem,
  answer: string,
): Promise<void> {
  type Entry = { question: string; answer: string; job: string; date: string; key?: string }
  let list: Entry[] = []
  try {
    list = JSON.parse(await $.fs.read(ANSWERS)) as Entry[]
  } catch {
    // No file yet.
  }
  const entry: Entry = {
    question: item.text,
    answer,
    job: jobId,
    date: new Date().toISOString().slice(0, 10),
    ...(item.key ? { key: item.key } : {}),
  }
  const at = list.findIndex(a => (item.key ? a.key === item.key : a.question === item.text))
  if (at >= 0) list[at] = entry
  else list.push(entry)
  await $.fs.write(ANSWERS, JSON.stringify(list, null, 2) + '\n')
}

async function answerItem(
  $: EngineInterface,
  jobId: string,
  item: NeedItem,
  answer: string,
): Promise<void> {
  await saveItems($, jobId, items => items.map(i => (i.id === item.id ? { ...i, answer } : i)))
  await rememberAnswer($, jobId, item, answer)
  let also = 0
  if (item.key) {
    const all = await read($, states)
    for (const [id, s] of Object.entries(all)) {
      if (id === jobId || s.state !== 'needs_you') continue
      const isSame = (i: NeedItem) => i.type === 'question' && i.key === item.key && !isResolved(i)
      if ((s.items ?? []).some(isSame)) {
        await saveItems($, id, items => items.map(i => (isSame(i) ? { ...i, answer } : i)))
        also++
      }
    }
  }
  $.ui.toast(
    also > 0
      ? `Saved — also answered for ${also} other job${also > 1 ? 's' : ''}`
      : 'Saved — remembered for future jobs',
  )
}

// ── Skills: requirements merged across jobs, reviewed once ──
const STOP = new Set(['the', 'and', 'for', 'with', 'years', 'year', 'experience', 'strong', 'ability', 'knowledge', 'proven', 'working', 'using', 'related', 'skills', 'including', 'preferred', 'required', 'plus', 'such', 'other'])
function words(text?: string): Set<string> {
  return new Set(
    String(text ?? '')
      .toLowerCase()
      .replace(/[^a-z0-9+#.]+/g, ' ')
      .split(' ')
      .filter(w => w.length > 2 && !STOP.has(w)),
  )
}
function similarity(a: Set<string>, b: Set<string>): number {
  let n = 0
  for (const w of a) if (b.has(w)) n++
  const u = a.size + b.size - n
  return u === 0 ? 0 : n / u
}

type TaxonomyEntry = { skill: string; category: string; patterns: RegExp[] }
let taxonomyCache: TaxonomyEntry[] | null = null
let taxonomyMtime = -1

function toRegex(p: string): RegExp | null {
  try {
    return new RegExp(p, 'i')
  } catch {
    return null
  }
}

// The shared skill names (apply_mod/skill_taxonomy.json): a requirement the
// analyzer did not name gets the first entry whose pattern matches.
// Reread when the file changes (the user may edit it; setup installs it).
async function loadTaxonomy($: EngineInterface): Promise<TaxonomyEntry[]> {
  const mtime = (await $.fs.stat(TAXONOMY).catch(() => undefined))?.mtimeMs ?? 0
  if (taxonomyCache && mtime === taxonomyMtime) return taxonomyCache
  taxonomyMtime = mtime
  try {
    const data = JSON.parse(await $.fs.read(TAXONOMY)) as {
      skills: { skill: string; category: string; patterns: string[] }[]
    }
    taxonomyCache = (data.skills ?? [])
      .filter(e => e && e.skill)
      .map(e => ({
        skill: e.skill,
        category: e.category || OTHER_SKILL,
        patterns: (e.patterns ?? []).map(toRegex).filter((r): r is RegExp => r !== null),
      }))
  } catch {
    taxonomyCache = []
  }
  return taxonomyCache
}

const OTHER_SKILL = 'Other requirements'
function skillOf(r: Requirement, taxonomy: readonly TaxonomyEntry[]): { skill: string; category: string } {
  if (r.skill) return { skill: r.skill, category: r.skill_category || 'Other requirements' }
  for (const text of [r.requirement ?? '', r.quote ?? '']) {
    for (const e of taxonomy) if (e.patterns.some(p => p.test(text))) return { skill: e.skill, category: e.category }
  }
  return { skill: OTHER_SKILL, category: 'Other requirements' }
}

const oneLine = (s?: string) => String(s ?? '').replace(/\s+/g, ' ').trim()
const unique = (list: string[]) => {
  const seen = new Set<string>()
  const out: string[] = []
  for (const s of list.map(oneLine).filter(Boolean)) {
    const k = s.toLowerCase()
    if (!seen.has(k)) {
      seen.add(k)
      out.push(s)
    }
  }
  return out
}

// Why a skill is marked the way it is, in plain words, built from what the
// analysis already recorded. Shown prefilled in the box; saved only if you press save.
function draftFor(status: Status, evidence: readonly Requirement['evidence'][number][], reasons: string[]): string {
  const ev = evidence
    .slice(0, 3)
    .map(e => `${e.ref}: ${oneLine(e.text)}`)
    .join('; ')
  const why = unique(reasons).slice(0, 2).join(' ')
  if (status === 'have') return ev ? `Evidence found: ${ev}.${why ? ` ${why}` : ''}` : why || 'Marked as covered; no evidence line was recorded.'
  if (status === 'partial')
    return `Kind of have it because: ${why || 'the evidence is adjacent or weaker than asked.'}${ev ? ` Closest evidence: ${ev}.` : ''}`
  return why
    ? `Not marked as had because: ${why}`
    : 'Nothing was found about this in your profile data (resume, claim catalog, your earlier answers).'
}

async function loadSkills($: EngineInterface): Promise<void> {
  const list = await read($, jobs)
  const allStates = await read($, states)
  const scope = await read($, skillScope)
  const taxonomy = await loadTaxonomy($)
  type Acc = {
    key: string
    text: string
    category: string
    members: SkillGroup['members']
    evidence: Requirement['evidence']
    reasons: Record<Status, string[]>
    userNotes: SkillGroup['userNotes']
    reviewed: boolean
    seed: Set<string> | null
  }
  const groups = new Map<string, Acc>()
  const others: Acc[] = []
  for (const row of list) {
    const st = allStates[row.id]?.state
    if (scope === 'open' && (st === 'submitted' || st === 'failed')) continue
    const c = await readChecklist($, row.id)
    if (!c) continue
    for (const r of c.requirements ?? []) {
      const { skill, category } = skillOf(r, taxonomy)
      let g: Acc | undefined
      if (skill === OTHER_SKILL) {
        // Unnamed requirements still merge when their wording is alike.
        const w = words(r.requirement)
        g = others.find(x => x.seed !== null && similarity(x.seed, w) >= 0.6)
        if (!g) {
          g = { key: `other${others.length}`, text: r.requirement, category, members: [], evidence: [], reasons: { have: [], partial: [], missing: [] }, userNotes: [], reviewed: true, seed: w }
          others.push(g)
        }
      } else {
        g = groups.get(skill)
        if (!g) {
          g = { key: `skill:${skill}`, text: skill, category, members: [], evidence: [], reasons: { have: [], partial: [], missing: [] }, userNotes: [], reviewed: true, seed: null }
          groups.set(skill, g)
        }
      }
      g.members.push({ job: row.id, company: c.job.company, req: r.id, requirement: r.requirement, status: r.status, weight: r.weight })
      for (const e of r.evidence ?? []) {
        if (!g.evidence.some(x => x.source === e.source && x.ref === e.ref)) g.evidence.push(e)
      }
      if ((r.reasoning ?? '').trim()) g.reasons[r.status].push(r.reasoning)
      if ((r.note ?? '').trim()) g.userNotes.push({ company: c.job.company, requirement: r.requirement, note: r.note.trim() })
      if (userChange(r) === null) g.reviewed = false
    }
  }
  const out: SkillGroup[] = []
  for (const g of [...groups.values(), ...others]) {
    const counts = { have: 0, partial: 0, missing: 0 }
    for (const m of g.members) counts[m.status]++
    // The skill is yours if any job's wording of it is covered: the best status wins.
    // Differences between jobs stay visible in the card (counts and the merged requirements).
    const status: Status = counts.have > 0 ? 'have' : counts.partial > 0 ? 'partial' : 'missing'
    const reqJobs = new Set(g.members.filter(m => m.weight === 'required').map(m => m.job))
    const reasons = g.reasons[status].length ? g.reasons[status] : [...g.reasons.have, ...g.reasons.partial, ...g.reasons.missing]
    out.push({
      key: g.key,
      text: g.text,
      category: g.category,
      status,
      importance: reqJobs.size > 0 ? 'required' : 'preferred',
      requiredIn: reqJobs.size,
      userNotes: g.userNotes,
      draft: draftFor(status, status === 'missing' ? [] : g.evidence, reasons),
      evidence: g.evidence.slice(0, 8),
      counts,
      reviewed: g.reviewed,
      members: g.members,
    })
  }
  // Type first (have, kind of have, don't have), then the highest importance, then breadth.
  out.sort(
    (a, b) =>
      STATUS_ORDER[a.status] - STATUS_ORDER[b.status] ||
      Number(b.importance === 'required') - Number(a.importance === 'required') ||
      b.requiredIn - a.requiredIn ||
      new Set(b.members.map(m => m.job)).size - new Set(a.members.map(m => m.job)).size ||
      a.text.localeCompare(b.text),
  )
  await update($, skills, () => out.slice(0, 200))
}

async function applyToGroup(
  $: EngineInterface,
  g: SkillGroup,
  patch: Partial<Requirement>,
  what: string,
): Promise<void> {
  for (const m of g.members) {
    const c = await readChecklist($, m.job)
    if (!c) continue
    c.requirements = c.requirements.map(r => (r.id === m.req ? { ...r, ...patch } : r))
    await $.fs.write(checklistPath(m.job), JSON.stringify(c, null, 2) + '\n')
    markRow(m.job, m.req)
    await logEdit($, { job: m.job, requirement: g.text, field: Object.keys(patch)[0], to: Object.values(patch)[0], via: 'skills-view' })
  }
  const changed = await flushFacts($)
  await scan($)
  await loadSkills($)
  const n = g.members.length
  $.ui.toast(`${what} — applied to ${n} job${n > 1 ? 's' : ''}${changed > 0 ? ', saved to your profile' : ''}`)
}


// "Open page": on macOS, bring the matching Chrome tab to the front instead
// of opening a new one. Best tab = same host, most shared ids (jobId,
// requisition number…) with the job's apply URL. Elsewhere, or when Chrome
// can't be scripted, open the URL in the default browser.
const LIST_TABS = `tell application "Google Chrome"
set out to ""
set wi to 0
repeat with w in windows
set wi to wi + 1
set ti to 0
repeat with t in tabs of w
set ti to ti + 1
set out to out & wi & "|" & ti & "|" & (URL of t) & linefeed
end repeat
end repeat
return out
end tell`

const hostOf = (u?: string) => (String(u ?? '').match(/^https?:\/\/([^/?#]+)/i)?.[1] ?? '').toLowerCase()
const idTokens = (u: string) =>
  (String(u ?? '').replace(/^https?:\/\/[^/?#]+/i, '').match(/[A-Za-z0-9]{5,}/g) ?? []).filter(t => /\d/.test(t))

type Platform = 'macos' | 'windows' | 'wsl' | 'linux' | 'unknown'
async function platformOf($: EngineInterface): Promise<Platform> {
  try {
    return ((await $.session.info()).platform ?? 'unknown') as Platform
  } catch {
    return 'unknown'
  }
}

// True when the matching Chrome tab was focused (or Chrome opened the URL).
async function focusChromeTab($: EngineInterface, url: string): Promise<boolean> {
  try {
    const listed = await $.process.run(['osascript', '-e', LIST_TABS])
    if (listed.exitCode !== 0) return false
    const host = hostOf(url)
    const tokens = idTokens(url)
    let best: { w: string; t: string; score: number } | null = null
    for (const line of listed.stdout.split('\n')) {
      const [w, t, ...rest] = line.split('|')
      const tabUrl = rest.join('|')
      if (!w || !t || hostOf(tabUrl) !== host) continue
      const score = tokens.filter(tok => tabUrl.includes(tok)).length
      if (!best || score > best.score) best = { w, t, score }
    }
    if (best) {
      const focused = await $.process.run([
        'osascript',
        '-e',
        `tell application "Google Chrome"
activate
set active tab index of window ${Number(best.w)} to ${Number(best.t)}
set index of window ${Number(best.w)} to 1
end tell`,
      ])
      if (focused.exitCode === 0) return true
    }
    const opened = await $.process.run(['open', '-a', 'Google Chrome', url])
    return opened.exitCode === 0
  } catch {
    return false
  }
}

// The platform's own opener: the default browser.
async function openDefault($: EngineInterface, url: string, platform: Platform): Promise<boolean> {
  // cmd.exe treats & | < > ^ as operators: escape them in the URL.
  const forCmd = url.replace(/[&|<>^]/g, m => `^${m}`)
  const tries: string[][] =
    platform === 'windows'
      ? [['cmd', '/c', 'start', '', forCmd]]
      : platform === 'wsl'
        ? [['wslview', url], ['cmd.exe', '/c', 'start', '', forCmd], ['xdg-open', url]]
        : platform === 'linux'
          ? [['xdg-open', url]]
          : platform === 'macos'
            ? [['open', url]]
            : [['open', url], ['xdg-open', url], ['cmd', '/c', 'start', '', forCmd]]
  for (const argv of tries) {
    try {
      const r = await $.process.run(argv)
      if (r.exitCode === 0) return true
    } catch {
      // Not on this system: try the next opener.
    }
  }
  return false
}

async function openInChrome($: EngineInterface, url: string): Promise<void> {
  const platform = await platformOf($)
  if ((platform === 'macos' || platform === 'unknown') && (await focusChromeTab($, url))) return
  if (await openDefault($, url, platform)) {
    $.ui.toast('Opened the page in your default browser')
    return
  }
  $.ui.toast(`Could not open a browser; open this page yourself: ${url}`)
}


// ── Workspace setup: config, engine install, /apply setup ──
async function loadConfig($: EngineInterface): Promise<void> {
  try {
    const cfg = JSON.parse(await $.fs.read(`${ROOT}/apply_mod/config.json`)) as { file_prefix?: string }
    isConfigured = true
    if (!(await read($, ready))) await update($, ready, () => true)
    const prefix = (cfg.file_prefix ?? '').trim()
    RESUME_PDF = prefix ? `${prefix}_Resume.pdf` : 'Resume.pdf'
    LETTER_PDF = prefix ? `${prefix}_Cover_Letter.pdf` : 'Cover_Letter.pdf'
  } catch {
    isConfigured = false
    if (await read($, ready)) await update($, ready, () => false)
  }
}

const TEXT_EXT = /\.(md|py|js|json|jsonl|txt|sh|ps1)$/i
// Files the user owns (workspace-relative): an update never overwrites them.
const USER_OWNED = new Set([
  'apply_mod/config.json',
  'apply_mod/learned/answers.json',
  'apply_mod/learned/edits.jsonl',
  'apply_mod/learned/sites.json',
  'apply_mod/skill_taxonomy.json',
])
const isUserOwned = (rel: string): boolean =>
  USER_OWNED.has(rel) || (rel.startsWith('jobhunt/config/') && !rel.endsWith('.example.json'))
// Platform tips shipped with the plugin: always refreshed here, so an update
// delivers new tips without touching the user's own learned/sites.json.
const SITES = 'apply_mod/learned/sites.json'
const SITES_UPSTREAM = 'apply_mod/learned/sites.upstream.json'

// Copies text files from `from` into <workspace>/<rel>, skipping the user's own files.
async function copyTree($: EngineInterface, from: string, rel: string): Promise<number> {
  let copied = 0
  const entries = await $.fs.list(from).catch(() => [])
  for (const e of entries) {
    if (e.isLink || e.name.startsWith('.') || e.name === '__pycache__') continue
    const r = `${rel}/${e.name}`
    if (e.kind === 'dir') {
      copied += await copyTree($, `${from}/${e.name}`, r)
      continue
    }
    if (e.kind !== 'file' || !TEXT_EXT.test(e.name)) continue
    const body = await $.fs.read(`${from}/${e.name}`)
    if (r === SITES) {
      await $.fs.write(`${ROOT}/${SITES_UPSTREAM}`, body)
      copied++
    }
    if (isUserOwned(r) && (await $.fs.exists(`${ROOT}/${r}`))) continue
    await $.fs.write(`${ROOT}/${r}`, body)
    copied++
  }
  return copied
}

// Copies the engine (instruction files, scripts, skill taxonomy, platform
// tips), the templates and the optional job-discovery kit from the plugin
// into the workspace. Never overwrites the user's own files.
async function installEngine($: EngineInterface): Promise<number> {
  const root = $.plugin.root
  let n = await copyTree($, `${root}/engine`, 'apply_mod')
  n += await copyTree($, `${root}/templates`, 'apply_mod/templates')
  n += await copyTree($, `${root}/jobhunt`, 'jobhunt')
  return n
}

function setupPrompt(): string {
  return [
    'Set up my job-application workspace.',
    '',
    `Follow ${ROOT}/apply_mod/SETUP.md exactly. Workspace folder: ${ROOT}`,
    `The engine files are in ${ROOT}/apply_mod/, the templates in ${ROOT}/apply_mod/templates/ and the optional job-discovery kit (if present) in ${ROOT}/jobhunt/. Ask me the questions in small batches; use only what I tell you and my real resume; never invent anything.`,
  ].join('\n')
}

async function startSetup($: EngineInterface): Promise<number> {
  const n = await installEngine($)
  submitSoon($, setupPrompt())
  return n
}

async function startAnalysis($: EngineInterface, url: string): Promise<void> {
  const clean = url.trim()
  await update($, pending, list => (list.includes(clean) ? list : [...list, clean]))
  await $.ui.open({ id: PANE, title: 'Apply' })
  submitSoon($, analysisPrompt(clean))
}

async function prepareDocs($: EngineInterface, id: string): Promise<void> {
  await writeState($, id, 'preparing', 'Prepare documents pressed')
  submitSoon($, preparePrompt(id))
}

async function approveApply($: EngineInterface, c: Checklist): Promise<void> {
  await update($, confirming, () => null)
  await writeState($, c.job.id, 'approved', 'Apply confirmed in the pane')
  submitSoon($, applyPrompt(c))
}

async function resumeApply($: EngineInterface, id: string): Promise<void> {
  await writeState($, id, 'approved', 'Resume pressed')
  submitSoon($, resumePrompt(id))
}

export const register: Register = (on, options) => {
  const configured = String((options as Record<string, unknown>)?.workspace ?? '').trim()
  if (configured) setRoot(configured)
  on('session.start', async ($, e, next) => {
    if (!ROOT) setRoot(e.cwd)
    await loadConfig($)
    await $.command.register({
      name: 'apply',
      description: 'Job applications: /apply <job url> analyzes a posting; /apply setup creates your workspace; /apply update refreshes the instructions; no argument opens the pane.',
    })
    void $.ui.open({ id: PANE, title: 'Apply' })
    await scan($).catch(() => undefined)
    $.clock.every(POLL_MS, () => {
      void scan($)
    })
    return next(e)
  })

  on('command.run', { command: 'apply' }, async ($, e) => {
    const arg = e.args.trim()
    if (arg === 'setup') {
      const n = await startSetup($)
      void $.ui.open({ id: PANE, title: 'Apply' })
      return { text: `Workspace: ${ROOT}\nCopied ${n} files into ${ROOT}/apply_mod/ (and jobhunt/ when the plugin ships it). Claude will now ask you a few questions to build your profile.` }
    }
    if (arg === 'update') {
      const n = await installEngine($)
      return {
        text: `Updated ${n} files in ${ROOT}/apply_mod/ and ${ROOT}/jobhunt/. Not touched: your config, answers, edits log, platform tips (new shipped tips are in apply_mod/learned/sites.upstream.json), skill taxonomy and jobhunt/config/.`,
      }
    }
    if (arg === '') {
      await $.ui.open({ id: PANE, title: 'Apply' })
      return {
        text: isConfigured
          ? 'Apply pane opened. Use /apply <job url> to analyze a posting.'
          : 'Apply pane opened. First run /apply setup to create your profile workspace.',
      }
    }
    if (!isUrl(arg)) {
      return { text: `That doesn't look like a URL: ${arg}\nUsage: /apply https://…  (or /apply setup, /apply update)` }
    }
    if (!isConfigured) {
      return { text: 'Your workspace is not set up yet. Run /apply setup first (it asks a few questions and builds your profile).' }
    }
    await startAnalysis($, arg)
    return { text: `Analyzing ${arg} — the checklist will appear in the Apply pane.` }
  })

  on('ui.render', { component: 'Pane', requestId: PANE }, async ($, e) => {
    const { Box, Text, Button, Input, Select, Link } = $.ui.resolve(e)
    const list = await read($, jobs)
    const waiting = await read($, pending)
    const current = await read($, checklist)
    const selectedId = await read($, selected)
    const allStates = await read($, states)
    const confirmingId = await read($, confirming)

    const isReady = await read($, ready)
    const header = (
      <Box flexDirection="column" marginBottom={1}>
        {!isReady && (
          <Box flexDirection="column" marginBottom={1} borderStyle="round" borderColor="yellow" paddingX={1}>
            <Text bold>Set up your workspace first</Text>
            <Text>
              Apply needs your profile (resume, contact details, standing answers). Setup copies the instructions
              into {ROOT || 'your workspace folder'} and Claude asks you a few questions. You can also type /apply setup.
            </Text>
            <Button
              key="setup-now"
              variant="primary"
              label="Set up now"
              onPress={async () => {
                const n = await startSetup($)
                $.ui.toast(`Setup started: ${n} files copied; answer Claude's questions in the chat`)
              }}
            />
          </Box>
        )}
        <Input
          key="new-url"
          label="Job URL"
          placeholder="Paste a job posting URL and press Enter"
          submitLabel="analyze"
          onSubmit={value => {
            if (isUrl(value)) void startAnalysis($, value)
            else $.ui.toast('Paste a full URL starting with https://')
          }}
        />
        {waiting.map(url => (
          <Box>
            <Text color="yellow">Analyzing… </Text>
            <Text dimColor>{url} </Text>
            <Button
              key={`drop-${url}`}
              label="dismiss"
              plain
              onPress={() => update($, pending, l => l.filter(u => u !== url))}
            />
          </Box>
        ))}
      </Box>
    )

    const jobList = (
      <Box flexDirection="column" marginBottom={1}>
        <Text bold>Jobs</Text>
        {list.length === 0 && <Text dimColor>No analyzed jobs yet.</Text>}
        {list.map(job => (
          <Button
            key={`job-${job.id}`}
            plain
            onPress={async () => {
              await update($, selected, () => job.id)
              await syncSelected($)
            }}
          >
            {job.id === selectedId ? '▸ ' : '  '}
            {job.company} — {job.title}{' '}
            <Text dimColor>
              {job.have}✅ {job.partial}🟡 {job.missing}❌
              {(s => (s ? ` · ${STATE_LABEL[s.state] ?? s.state}` : ''))(allStates[job.id])}
            </Text>
          </Button>
        ))}
      </Box>
    )

    // Status board: everything waiting on the user, in one place, with what to do.
    const viewNow = await read($, view)
    const skillGroups = await read($, skills)
    const byId = new Map(list.map(j => [j.id, j]))
    const ids = Object.keys(allStates)
    const of = (st: string) => ids.filter(id => allStates[id]?.state === st)
    const waitingOnYou = of('needs_you')
    const readyIds = waitingOnYou.filter(id => itemsReady(allStates[id]))
    const working = ids.filter(id => ['preparing', 'approved', 'in_progress'].includes(allStates[id]?.state ?? ''))
    const submittedIds = of('submitted')
    const name = (id: string) => {
      const j = byId.get(id)
      return j ? `${j.company} — ${j.title}` : id
    }
    const when = (id: string) => String(allStates[id]?.updated_at ?? '').slice(5, 16).replace('T', ' ')

    const tabs = (
      <Box marginBottom={1}>
        {(
          [
            ['todo', `To do (${waitingOnYou.length})`],
            ['skills', 'Skills'],
            ['jobs', `Jobs (${list.length})`],
          ] as const
        ).map(([v, label]) => (
          <Button
            key={`tab-${v}`}
            plain
            variant={viewNow === v ? 'primary' : undefined}
            label={viewNow === v ? `[ ${label} ]` : `  ${label}  `}
            onPress={async () => {
              await update($, view, () => v)
              if (v === 'skills') await loadSkills($)
            }}
          />
        ))}
      </Box>
    )

    const itemView = (id: string, item: NeedItem) => {
      const done = isResolved(item)
      if (item.type === 'task') {
        return (
          <Box key={`item-${id}-${item.id}`}>
            <Text color={done ? 'green' : undefined}>{done ? '☑' : '☐'} {item.text} </Text>
            <Button
              key={`task-${id}-${item.id}`}
              plain
              label={done ? 'undo' : 'Done'}
              variant={done ? undefined : 'primary'}
              onPress={() => saveItems($, id, items => items.map(i => (i.id === item.id ? { ...i, done: !i.done } : i)))}
            />
          </Box>
        )
      }
      return (
        <Box key={`item-${id}-${item.id}`} flexDirection="column">
          <Text color={done ? 'green' : 'yellow'}>{done ? '✔' : '❓'} {item.text}</Text>
          {item.options && item.options.length > 0 ? (
            <Box>
              {item.options.map(o => (
                <Button
                  key={`ans-${id}-${item.id}-${o}`}
                  plain
                  variant={item.answer === o ? 'primary' : undefined}
                  label={item.answer === o ? `● ${o}` : `○ ${o}`}
                  onPress={() => answerItem($, id, item, o)}
                />
              ))}
            </Box>
          ) : (
            <Input
              key={`ans-${id}-${item.id}`}
              label="Answer"
              value={item.answer ?? ''}
              placeholder="Type your answer and press Enter"
              submitLabel="save"
              onSubmit={value => {
                if (value.trim()) void answerItem($, id, item, value.trim())
              }}
            />
          )}
        </Box>
      )
    }

    const board = (
      <Box flexDirection="column" marginBottom={1} borderStyle="round" borderColor={waitingOnYou.length ? 'yellow' : 'green'} paddingX={1}>
        <Text bold>
          To do — {waitingOnYou.length} waiting on you · {working.length} Claude working · {submittedIds.length} submitted
        </Text>
        {waitingOnYou.length === 0 && working.length === 0 && <Text dimColor>Nothing is waiting on you.</Text>}
        {readyIds.length > 0 && (
          <Button
            key="resume-all"
            variant="primary"
            label={`Resume all that are ready (${readyIds.length})`}
            onPress={async () => {
              for (const id of readyIds) await resumeApply($, id)
            }}
          />
        )}
        {waitingOnYou.map(id => {
          const s = allStates[id]
          if (!s) return null
          const items = s.items ?? []
          return (
            <Box key={`todo-${id}`} flexDirection="column" marginTop={1}>
              <Text bold color={itemsReady(s) ? 'green' : 'yellow'}>
                {itemsReady(s) ? '✔ ready' : '✋'} {name(id)} <Text dimColor>(updated {when(id)} UTC)</Text>
              </Text>
              {items.length > 0 ? items.map(item => itemView(id, item)) : s.needs ? <Text>{s.needs}</Text> : null}
              <Box>
                {s.apply_url ? (
                  <Button key={`todo-page-${id}`} plain label="Open page in Chrome" onPress={() => openInChrome($, s.apply_url as string)} />
                ) : null}
                {s.apply_url ? <Text> · </Text> : null}
                <Button key={`todo-resume-${id}`} variant="primary" label="Done — resume" onPress={() => resumeApply($, id)} />
                <Text> </Text>
                <Button
                  key={`todo-open-${id}`}
                  plain
                  label="details"
                  onPress={async () => {
                    await update($, selected, () => id)
                    await update($, view, () => 'jobs')
                    await syncSelected($)
                  }}
                />
              </Box>
            </Box>
          )
        })}
        {working.map(id => (
          <Text key={`work-${id}`} dimColor>⏳ {name(id)} — Claude is working (updated {when(id)} UTC)</Text>
        ))}
        {submittedIds.length > 0 && (
          <Text color="green">✅ Submitted: {submittedIds.map(name).join(' · ')}</Text>
        )}
      </Box>
    )

    const scopeNow = await read($, skillScope)
    const catNow = await read($, skillCat)
    const categories = [...new Set(skillGroups.map(g => g.category))]
    const shown = skillGroups.filter(g => !catNow || g.category === catNow)
    const jobsOf = (g: SkillGroup) => new Set(g.members.map(m => m.job)).size
    // Graphical importance: ▰▰▰ must have (red) … ▰▱▱ nice to have. The most demanding job decides.
    const importanceBar = (g: SkillGroup) =>
      g.importance === 'required' ? (
        <Text>
          <Text color="red" bold>▰▰▰ Must have</Text>
          <Text dimColor> · required by {g.requiredIn} of {jobsOf(g)} job{jobsOf(g) > 1 ? 's' : ''}</Text>
        </Text>
      ) : (
        <Text>
          <Text color="blue">▰</Text>
          <Text dimColor>▱▱ Nice to have · preferred in {jobsOf(g)} job{jobsOf(g) > 1 ? 's' : ''}</Text>
        </Text>
      )
    const skillCard = (g: SkillGroup) => {
      const mustBy = new Set(g.members.filter(m => m.weight === 'required').map(m => m.company))
      const companies = [...new Set(g.members.map(m => m.company))]
      const mixed = [g.counts.have, g.counts.partial, g.counts.missing].filter(n => n > 0).length > 1
      return (
        <Box
          key={`skill-${g.key}`}
          flexDirection="column"
          marginBottom={1}
          borderStyle="round"
          borderColor={g.reviewed ? 'green' : g.status === 'have' ? 'green' : g.status === 'partial' ? 'yellow' : 'red'}
          paddingX={1}
        >
          <Text bold>
            {ICON[g.status]} {g.text}
            <Text dimColor> · {g.category}{g.reviewed ? ' · reviewed' : ''}</Text>
          </Text>
          {importanceBar(g)}
          <Text dimColor>
            {companies.map(c => (mustBy.has(c) ? `${c} (must)` : c)).join(', ')}
            {mixed ? ` · ${g.counts.have}✅ ${g.counts.partial}🟡 ${g.counts.missing}❌ across these jobs` : ''}
          </Text>
          {mixed && (
            <Text color="yellow">
              Jobs word this differently: {g.counts.have} covered, {g.counts.partial} partly, {g.counts.missing} not. The status above is the best of them; see each below.
            </Text>
          )}
          {g.members.slice(0, 6).map(m => (
            <Text key={`m-${g.key}-${m.job}-${m.req}`} dimColor>
              {ICON[m.status]} {m.company}: {oneLine(m.requirement).slice(0, 110)}
            </Text>
          ))}
          {g.members.length > 6 && <Text dimColor>… and {g.members.length - 6} more requirements</Text>}
          {g.userNotes.slice(0, 3).map(n => (
            <Text key={`un-${g.key}-${n.company}-${n.requirement}`} color="cyan">
              Your earlier note ({n.company}: {oneLine(n.requirement).slice(0, 60)}): {oneLine(n.note).slice(0, 160)}
            </Text>
          ))}
          {g.status !== 'missing' &&
            g.evidence.slice(0, 3).map(e => (
              <Text key={`ev-${g.key}-${e.source}-${e.ref}`} dimColor>
                ◦ {e.ref}: {oneLine(e.text).slice(0, 140)}
              </Text>
            ))}
          <Select
            key={`skill-status-${g.key}`}
            label="Status for all"
            options={STATUS_OPTIONS}
            value={g.status}
            onSelect={value => applyToGroup($, g, { status: value as Status }, 'Status saved')}
          />
          <Input
            key={`skill-note-${g.key}`}
            label={
              g.status === 'have'
                ? 'Why you have it (evidence found)'
                : g.status === 'partial'
                  ? 'Why it is only partly covered'
                  : 'Why it is marked missing'
            }
            rows={3}
            value={g.draft}
            placeholder="Applies to every job listed above"
            submitLabel="save"
            onSubmit={value => applyToGroup($, g, { note: value }, 'Note saved')}
          />
        </Box>
      )
    }
    const skillsView = (
      <Box flexDirection="column" marginBottom={1}>
        <Text bold>Skills across your {scopeNow === 'open' ? 'open' : 'analyzed'} applications ({shown.length})</Text>
        <Text dimColor>
          Each skill shows once, however many jobs ask for it. The bar shows the highest importance any job gives it. Sorted: have it, kind of have it, don't have it; then most important first. The box starts with what the analysis found; edits apply to every job listed and are saved for future jobs.
        </Text>
        <Box>
          <Button
            key="scope-open"
            plain
            variant={scopeNow === 'open' ? 'primary' : undefined}
            label={scopeNow === 'open' ? '[ Open jobs ]' : '  Open jobs  '}
            onPress={async () => {
              await update($, skillScope, () => 'open')
              await loadSkills($)
            }}
          />
          <Button
            key="scope-all"
            plain
            variant={scopeNow === 'all' ? 'primary' : undefined}
            label={scopeNow === 'all' ? '[ All jobs ]' : '  All jobs  '}
            onPress={async () => {
              await update($, skillScope, () => 'all')
              await loadSkills($)
            }}
          />
        </Box>
        {categories.length > 1 && (
          <Select
            key="skill-category"
            label="Category"
            options={[{ value: '', label: 'All categories' }, ...categories.map(c => ({ value: c, label: c }))]}
            value={catNow}
            onSelect={value => update($, skillCat, () => value as string)}
          />
        )}
        {shown.length === 0 && <Text dimColor>Nothing here (no analyzed jobs in this scope).</Text>}
        {(['have', 'partial', 'missing'] as const).map(st => {
          const rows = shown.filter(g => g.status === st)
          if (rows.length === 0) return null
          return (
            <Box key={`sec-${st}`} flexDirection="column">
              <Text bold color={st === 'have' ? 'green' : st === 'partial' ? 'yellow' : 'red'}>
                {STATUS_TITLE[st]} ({rows.length})
              </Text>
              {rows.map(skillCard)}
            </Box>
          )
        })}
      </Box>
    )

    if (viewNow === 'todo') {
      return (
        <Box flexDirection="column">
          {header}
          {tabs}
          {board}
        </Box>
      )
    }
    if (viewNow === 'skills') {
      return (
        <Box flexDirection="column">
          {header}
          {tabs}
          {skillsView}
        </Box>
      )
    }

    if (!current || current.job?.id !== selectedId) {
      return (
        <Box flexDirection="column">
          {header}
          {tabs}
          {jobList}
          {list.length > 0 && <Text dimColor>Pick a job to review its checklist.</Text>}
        </Box>
      )
    }

    const job = current.job
    const facts = [job.location, job.work_model, job.employment_type, job.compensation]
      .filter(Boolean)
      .join(' · ')

    const jobState = allStates[job.id] ?? null
    const st = jobState?.state ?? null
    const folder = `${APPS}/${job.id}`
    const hasDocs = !!(await $.fs.stat(`${folder}/${RESUME_PDF}`).catch(() => undefined))
    const blockerCount = (current.blockers ?? []).length
    const isBusy = st === 'preparing' || st === 'approved' || st === 'in_progress'
    const isConfirming = confirmingId === job.id

    const actions = (
      <Box
        flexDirection="column"
        marginBottom={1}
        borderStyle="round"
        borderColor={st === 'submitted' ? 'green' : st === 'needs_you' ? 'yellow' : st === 'failed' ? 'red' : 'blue'}
        paddingX={1}
      >
        <Text bold>{st ? STATE_LABEL[st] ?? st : 'Not applied yet'}</Text>
        {st === 'needs_you' && jobState?.needs && <Text color="yellow">{jobState.needs}</Text>}
        {st === 'failed' && jobState?.history?.length ? (
          <Text dimColor>{jobState.history.at(-1)?.note}</Text>
        ) : null}
        {jobState?.apply_url && (
          <Button key="page-chrome" plain label="Open application page in Chrome" onPress={() => openInChrome($, jobState.apply_url as string)} />
        )}
        {hasDocs && (
          <Box>
            <Link href={`file://${folder}/${RESUME_PDF}`} label="Resume PDF" />
            <Text> · </Text>
            <Link href={`file://${folder}/${LETTER_PDF}`} label="Cover letter PDF" />
          </Box>
        )}
        {st === 'needs_you' && (
          <Button
            key="resume-apply"
            variant="primary"
            label="Resume — I've done it"
            onPress={() => resumeApply($, job.id)}
          />
        )}
        {st !== 'submitted' && !isBusy && st !== 'needs_you' && !isConfirming && (
          <Box>
            <Button
              key="prepare"
              label={hasDocs ? 'Rewrite documents' : 'Prepare documents'}
              onPress={() => prepareDocs($, job.id)}
            />
            <Text> </Text>
            <Button
              key="apply"
              variant="primary"
              label={blockerCount > 0 ? `Apply (⛔ ${blockerCount} blocker${blockerCount > 1 ? 's' : ''})` : 'Apply'}
              onPress={() => update($, confirming, () => job.id)}
            />
          </Box>
        )}
        {isConfirming && st !== 'submitted' && !isBusy && (
          <Box flexDirection="column">
            <Text color="yellow">
              Claude will {hasDocs ? '' : 'write the resume and cover letter, then '}open the application in Chrome, fill it and submit it. It pauses and notifies you for passwords, codes, CAPTCHAs or answers it doesn't know.
            </Text>
            <Box>
              <Button
                key="apply-confirm"
                variant="primary"
                label="Confirm — submit this application"
                onPress={() => approveApply($, current)}
              />
              <Text> </Text>
              <Button key="apply-cancel" label="Cancel" onPress={() => update($, confirming, () => null)} />
            </Box>
          </Box>
        )}
        {isBusy && <Text dimColor>Claude is working on it in the chat.</Text>}
      </Box>
    )

    return (
      <Box flexDirection="column">
        {header}
        {tabs}
        {jobList}

        <Box flexDirection="column" marginBottom={1}>
          <Text bold>
            {job.title} — {job.company}
          </Text>
          <Link href={job.url} label={job.url} />
          {facts !== '' && <Text dimColor>{facts}</Text>}
          {job.duplicate_note && <Text color="yellow">⚠ {job.duplicate_note}</Text>}
          <Text>{current.summary}</Text>
          {(current.blockers ?? []).map(b => (
            <Text color="red">
              ⛔ {b.type}: “{b.quote}”{b.note ? ` — ${b.note}` : ''}
            </Text>
          ))}
          <Text bold>{summaryLine(current.requirements)}</Text>
          <Button
            key="reanalyze"
            label="Re-analyze"
            plain
            dimColor
            onPress={() => startAnalysis($, job.url)}
          />
        </Box>

        {actions}

        {current.requirements.map(r => (
          <Box
            flexDirection="column"
            marginBottom={1}
            borderStyle="round"
            borderColor={r.status === 'have' ? 'green' : r.status === 'partial' ? 'yellow' : 'red'}
            paddingX={1}
          >
            <Text bold>
              {ICON[r.status]} {r.requirement}{' '}
              <Text dimColor>
                · {r.weight}
                {r.status !== r.ai_status ? ` · Claude said ${ICON[r.ai_status]}` : ''}
              </Text>
            </Text>
            <Text dimColor>“{r.quote}”</Text>
            <Select
              key={`status-${r.id}`}
              label="Status"
              options={STATUS_OPTIONS}
              value={r.status}
              onSelect={async value => {
                const { before } = await patchRequirement($, r.id, () => ({
                  status: value as Status,
                }))
                if (before && before.status !== value) {
                  await logEdit($, {
                    job: job.id,
                    requirement: r.requirement,
                    field: 'status',
                    ai: r.ai_status,
                    from: before.status,
                    to: value,
                  })
                  await remember($, job.id, r.id, 'Status saved')
                }
              }}
            />
            {r.evidence.length > 0 && (
              <Text dimColor>
                Evidence: {r.evidence.map(ev => `${ev.ref} — ${ev.text}`).join(' | ')}
              </Text>
            )}
            {r.reasoning && <Text dimColor>Why: {r.reasoning}</Text>}
            {r.status !== 'missing' && (
              <Input
                key={`wording-${r.id}`}
                label="Resume wording"
                rows={2}
                value={r.proposed_wording ?? ''}
                placeholder="Empty: Claude drafts it when building the resume"
                submitLabel="save"
                onInput={value => {
                  markRow(job.id, r.id)
                  void patchRequirement($, r.id, old => ({
                    proposed_wording: value,
                    ai_proposed_wording:
                      old.ai_proposed_wording === undefined
                        ? old.proposed_wording
                        : old.ai_proposed_wording,
                  }))
                }}
                onSubmit={async value => {
                  const { after } = await patchRequirement($, r.id, old => ({
                    proposed_wording: value,
                    ai_proposed_wording:
                      old.ai_proposed_wording === undefined
                        ? old.proposed_wording
                        : old.ai_proposed_wording,
                  }))
                  if (after && after.ai_proposed_wording !== value) {
                    await logEdit($, {
                      job: job.id,
                      requirement: r.requirement,
                      field: 'proposed_wording',
                      ai: after.ai_proposed_wording,
                      to: value,
                    })
                  }
                  await remember($, job.id, r.id, 'Wording saved')
                }}
              />
            )}
            {r.status === 'missing' && (
              <Text dimColor>Not in the resume. Your note goes in the cover letter.</Text>
            )}
            {r.status !== 'have' && (
              <Input
                key={`note-${r.id}`}
                label={r.status === 'partial' ? 'How you have it' : 'What covers this gap'}
                rows={2}
                value={r.note ?? ''}
                placeholder={
                  r.status === 'partial'
                    ? 'Guides how the resume line is reworded'
                    : 'Goes in the cover letter, e.g. interest or a related strength'
                }
                submitLabel="save"
                onInput={value => {
                  markRow(job.id, r.id)
                  void patchRequirement($, r.id, () => ({ note: value }))
                }}
                onSubmit={async value => {
                  const { before } = await patchRequirement($, r.id, () => ({ note: value }))
                  if (before && (before.note ?? '') !== value) {
                    await logEdit($, {
                      job: job.id,
                      requirement: r.requirement,
                      field: 'note',
                      status: before.status,
                      to: value,
                    })
                  }
                  await remember($, job.id, r.id, 'Note saved')
                }}
              />
            )}
          </Box>
        ))}
      </Box>
    )
  })
}
