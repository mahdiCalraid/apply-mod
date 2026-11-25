import { expect, test } from 'claude-code/testing'

const APPS = '/ws/_applications'

const json = (text?: string) => JSON.parse(text ?? 'null')
const ran = (exitCode: number, stdout = '', stderr = '') => ({
  value: { exitCode, stdout, stderr, isStdoutTruncated: false, isStderrTruncated: false },
})

// A typed /apply run, as the prompt box sends it.
const cmd = (args: string) => ({
  command: 'apply',
  args,
  origin: { kind: 'composer' as const },
  presentation: { isFullscreen: false, columns: 80 },
})

const PANE = {
  plugin: 'apply',
  component: 'Pane',
  requestId: 'apply',
  props: {
    title: 'Apply',
    isFocused: false,
    bodyColumns: 80,
    placement: 'dock',
    scroll: { offset: 0, bodyRows: 40 },
    view: {},
  },
} as const

const CHECKLIST = {
  schema: 'apply-checklist/1',
  job: { id: 'acme-ai-engineer', company: 'Acme', title: 'AI Engineer', url: 'https://example.com/job' },
  summary: 'An applied AI role.',
  blockers: [{ type: 'clearance', quote: 'Active security clearance required', note: '' }],
  requirements: [
    {
      id: 'R1', requirement: 'Production Python', quote: '5+ years of Python', weight: 'required',
      category: 'skill', ai_status: 'have', status: 'have',
      evidence: [{ source: 'resume', ref: 'Acme Corp', text: 'Python optimization' }],
      reasoning: 'Direct.', proposed_wording: 'Built production Python systems', note: '',
    },
    {
      id: 'R2', requirement: 'Azure ML', quote: 'Azure ML', weight: 'preferred',
      category: 'tool', ai_status: 'missing', status: 'missing',
      evidence: [], reasoning: 'None.', proposed_wording: null, note: '',
    },
  ],
}

function engineFs(on: any, files: Record<string, string>) {
  on('fs.list', () => {
    const names = new Set<string>(['acme-ai-engineer'])
    for (const f of Object.keys(files)) {
      const m = f.startsWith(`${APPS}/`) ? f.slice(APPS.length + 1).split('/')[0] : ''
      if (m) names.add(m)
    }
    return { value: [...names].map(name => ({ name, kind: 'dir', size: 0, mtimeMs: 0, isLink: false })) }
  })
  on('fs.stat', (_: unknown, e: any) =>
    files[e.path] !== undefined
      ? { value: { kind: 'file', size: 1, mtimeMs: 1000, isLink: false } }
      : { deny: 'ENOENT' },
  )
  on('fs.read', (_: unknown, e: any) =>
    files[e.path] !== undefined ? { value: files[e.path] } : { deny: 'ENOENT' },
  )
  on('fs.write', (_: unknown, e: any) => {
    files[e.path] = e.text
    return { value: undefined }
  })
}

test('/apply with a URL marks it pending and asks Claude to analyze it', async ($, on) => {
  const prompts: string[] = []
  on('command.register', () => ({ value: { command: 'apply' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('clock.after', () => ({ value: undefined }))
  on('prompt.submit', (_, e) => {
    prompts.push(e.text)
    return { text: e.text }
  })

  const files: Record<string, string> = { '/ws/apply_mod/config.json': JSON.stringify({ file_prefix: 'Jordan_Lee' }) }
  engineFs(on, files)
  on('clock.every', () => ({ deny: 'no timers in this test' }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  await $.session.start({ cwd: '/ws', surface: 'desktop', isInteractive: true })

  const result = await $.command.run(cmd('https://example.com/job'))
  expect(result.text).toContain('Analyzing https://example.com/job')

  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  await ui.press({ key: 'tab-jobs' })
  expect((await ui.find({ type: 'Text', text: /Analyzing/ }))?.text).toBe('Analyzing… ')
  // The prompt is submitted from a timer just after the command returns.
  for (let i = 0; i < 50 && prompts.length === 0; i++) await ui.find({ type: 'Text' })
  expect(prompts[0]).toContain('apply_mod/ANALYZE.md')
  await ui.unmount()
})

test('before setup, a URL asks you to run /apply setup and the pane offers Set up now', async ($, on) => {
  engineFs(on, {})
  on('command.register', () => ({ value: { command: 'apply' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('clock.every', () => ({ deny: 'no timers in this test' }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  await $.session.start({ cwd: '/ws', surface: 'desktop', isInteractive: true })

  const result = await $.command.run(cmd('https://example.com/job'))
  expect(result.text).toContain('/apply setup')
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect(await ui.find({ type: 'Button', key: 'setup-now' })).toBeDefined()
  await ui.unmount()
})

test('/apply rejects text that is not a URL', async ($, on) => {
  on('command.register', () => ({ value: { command: 'apply' } }))
  const result = await $.command.run(cmd('not a url'))
  expect(result.text).toContain("doesn't look like a URL")
})

test('the pane shows a checklist and saves a status change', async ($, on) => {
  const files: Record<string, string> = {
    [`${APPS}/acme-ai-engineer/checklist.json`]: JSON.stringify(CHECKLIST),
  }
  engineFs(on, files)
  on('command.register', () => ({ value: { command: 'apply' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('clock.every', () => ({ deny: 'no timers in this test' }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))

  await $.session.start({ cwd: '/ws', surface: 'desktop', isInteractive: true })

  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  await ui.press({ key: 'tab-jobs' })
  const job = await ui.find({ type: 'Button', key: 'job-acme-ai-engineer' })
  expect(job).toBeDefined()
  await ui.press({ key: 'job-acme-ai-engineer' })

  expect((await ui.find({ type: 'Text', text: /1 required/ }))?.text).toContain('1 ✅')
  expect(await ui.find({ type: 'Text', text: /clearance/ })).toBeDefined()
  // A missing requirement has no resume-wording field.
  expect(await ui.find({ type: 'Input', key: 'wording-R2' })).toBeUndefined()
  expect(await ui.find({ type: 'Input', key: 'note-R2' })).toBeDefined()

  await ui.select({ key: 'status-R2', value: 'partial' })
  const saved = json(files[`${APPS}/acme-ai-engineer/checklist.json`])
  expect(saved.requirements[1].status).toBe('partial')
  expect(saved.requirements[1].ai_status).toBe('missing')
  expect(files['/ws/apply_mod/learned/edits.jsonl']).toContain('"to":"partial"')
  await ui.unmount()
})

test('Apply asks to confirm, then records approval and asks Claude to apply', async ($, on) => {
  const files: Record<string, string> = {
    [`${APPS}/acme-ai-engineer/checklist.json`]: JSON.stringify(CHECKLIST),
  }
  const prompts: string[] = []
  engineFs(on, files)
  on('command.register', () => ({ value: { command: 'apply' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('clock.every', () => ({ deny: 'no timers in this test' }))
  on('clock.after', () => ({ value: undefined }))
  on('prompt.submit', (_, e) => {
    prompts.push(e.text)
    return { text: e.text }
  })
  on('session.start', (_, e) => ({ cwd: e.cwd }))

  await $.session.start({ cwd: '/ws', surface: 'desktop', isInteractive: true })
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  await ui.press({ key: 'tab-jobs' })
  await ui.press({ key: 'job-acme-ai-engineer' })

  expect(await ui.find({ type: 'Text', text: /Not applied yet/ })).toBeDefined()
  expect(await ui.find({ type: 'Button', key: 'apply' })).toBeDefined()
  expect(await ui.find({ type: 'Button', text: /1 blocker/ })).toBeDefined()

  // First press only asks to confirm; nothing is written or sent.
  await ui.press({ key: 'apply' })
  expect(await ui.find({ type: 'Button', key: 'apply-confirm' })).toBeDefined()
  expect(files[`${APPS}/acme-ai-engineer/state.json`]).toBeUndefined()

  await ui.press({ key: 'apply-confirm' })
  const state = json(files[`${APPS}/acme-ai-engineer/state.json`])
  expect(state.state).toBe('approved')
  expect(state.history[0].note).toContain('Apply confirmed')
  expect(await ui.find({ type: 'Text', text: /Approved/ })).toBeDefined()
  expect(await ui.find({ type: 'Button', key: 'apply' })).toBeUndefined()

  for (let i = 0; i < 50 && prompts.length === 0; i++) await ui.find({ type: 'Text' })
  expect(prompts[0]).toContain('apply_mod/APPLY.md')
  expect(prompts[0]).toContain('approval to fill and submit this one application')
  await ui.unmount()
})

test('a job that needs you shows what to do and a Resume button', async ($, on) => {
  const files: Record<string, string> = {
    [`${APPS}/acme-ai-engineer/checklist.json`]: JSON.stringify(CHECKLIST),
    [`${APPS}/acme-ai-engineer/state.json`]: JSON.stringify({
      schema: 'apply-state/1',
      state: 'needs_you',
      needs: 'Choose a password and create the Workday account in the open tab.',
      apply_url: 'https://acme.wd1.myworkdayjobs.com/apply',
      updated_at: '2026-11-09T00:00:00Z',
      history: [{ at: '2026-11-09T00:00:00Z', state: 'needs_you', note: 'account' }],
    }),
  }
  engineFs(on, files)
  on('command.register', () => ({ value: { command: 'apply' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('clock.every', () => ({ deny: 'no timers in this test' }))
  on('clock.after', () => ({ value: undefined }))
  const prompts: string[] = []
  on('prompt.submit', (_, e) => {
    prompts.push(e.text)
    return { text: e.text }
  })
  on('session.start', (_, e) => ({ cwd: e.cwd }))

  await $.session.start({ cwd: '/ws', surface: 'desktop', isInteractive: true })
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  await ui.press({ key: 'tab-jobs' })
  await ui.press({ key: 'job-acme-ai-engineer' })

  expect(await ui.find({ type: 'Text', text: /create the Workday account/ })).toBeDefined()
  expect(await ui.find({ type: 'Button', key: 'apply' })).toBeUndefined()
  await ui.press({ key: 'resume-apply' })
  expect(json(files[`${APPS}/acme-ai-engineer/state.json`]).state).toBe('approved')
  for (let i = 0; i < 50 && prompts.length === 0; i++) await ui.find({ type: 'Text' })
  expect(prompts[0]).toContain('Resuming')
  await ui.unmount()
})

test('the to-do board lists what waits on you without opening a job, and resumes from there', async ($, on) => {
  const files: Record<string, string> = {
    [`${APPS}/acme-ai-engineer/checklist.json`]: JSON.stringify(CHECKLIST),
    [`${APPS}/acme-ai-engineer/state.json`]: JSON.stringify({
      schema: 'apply-state/1',
      state: 'needs_you',
      needs: 'Tick the two acknowledge boxes in the open Acme tab.',
      apply_url: 'https://acme.example/apply',
      updated_at: '2026-11-11T05:00:00Z',
      history: [{ at: '2026-11-11T05:00:00Z', state: 'needs_you', note: 'consent' }],
    }),
  }
  engineFs(on, files)
  on('command.register', () => ({ value: { command: 'apply' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('clock.every', () => ({ deny: 'no timers in this test' }))
  on('clock.after', () => ({ value: undefined }))
  const prompts: string[] = []
  on('prompt.submit', (_, e) => {
    prompts.push(e.text)
    return { text: e.text }
  })
  on('session.start', (_, e) => ({ cwd: e.cwd }))

  await $.session.start({ cwd: '/ws', surface: 'desktop', isInteractive: true })
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })

  expect(await ui.find({ type: 'Text', text: /1 waiting on you/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /Tick the two acknowledge boxes/ })).toBeDefined()
  await ui.press({ key: 'todo-resume-acme-ai-engineer' })
  expect(json(files[`${APPS}/acme-ai-engineer/state.json`]).state).toBe('approved')
  for (let i = 0; i < 50 && prompts.length === 0; i++) await ui.find({ type: 'Text' })
  expect(prompts[0]).toContain('Resuming')
  await ui.unmount()
})

test('answering a question once answers the same question in other jobs and is remembered', async ($, on) => {
  const beta = { ...CHECKLIST, job: { ...CHECKLIST.job, id: 'beta-ml', company: 'Beta' } }
  const mkState = (needs: string) =>
    JSON.stringify({
      schema: 'apply-state/1',
      state: 'needs_you',
      needs,
      items: [{ id: 'q1', type: 'question', key: 'relocate', text: 'Are you willing to relocate?', options: ['Yes', 'No'] }],
      updated_at: '2026-11-11T05:00:00Z',
      history: [],
    })
  const ANSWERS = '/ws/apply_mod/learned/answers.json'
  const files: Record<string, string> = {
    [`${APPS}/acme-ai-engineer/checklist.json`]: JSON.stringify(CHECKLIST),
    [`${APPS}/acme-ai-engineer/state.json`]: mkState('relocation'),
    [`${APPS}/beta-ml/checklist.json`]: JSON.stringify(beta),
    [`${APPS}/beta-ml/state.json`]: mkState('relocation'),
  }
  engineFs(on, files)
  on('command.register', () => ({ value: { command: 'apply' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('clock.every', () => ({ deny: 'no timers in this test' }))
  on('clock.after', () => ({ value: undefined }))
  on('prompt.submit', (_, e) => ({ text: e.text }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))

  await $.session.start({ cwd: '/ws', surface: 'desktop', isInteractive: true })
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  await ui.press({ key: 'ans-acme-ai-engineer-q1-No' })
  for (let i = 0; i < 50 && !files[ANSWERS]; i++) await ui.find({ type: 'Text' })

  expect(json(files[`${APPS}/acme-ai-engineer/state.json`]).items[0].answer).toBe('No')
  expect(json(files[`${APPS}/beta-ml/state.json`]).items[0].answer).toBe('No')
  const saved = json(files[ANSWERS])
  expect(saved[0]).toMatchObject({ key: 'relocate', answer: 'No' })
  expect(await ui.find({ type: 'Button', key: 'resume-all' })).toBeDefined()
  await ui.unmount()
})

test('the skills view shows each skill once, with evidence, importance and sorted by type', async ($, on) => {
  const TAXONOMY = '/ws/apply_mod/skill_taxonomy.json'
  const taxonomy = {
    skills: [
      { skill: 'Microsoft Azure', category: 'Cloud & platforms', patterns: ['azure'] },
      { skill: 'Python', category: 'Programming & data', patterns: ['python'] },
    ],
  }
  const beta = {
    ...CHECKLIST,
    job: { ...CHECKLIST.job, id: 'beta-ml', company: 'Beta' },
    requirements: [
      { ...CHECKLIST.requirements[1], id: 'R9', requirement: 'Experience with Azure ML', weight: 'required', reasoning: 'No Azure in the evidence.' },
      { ...CHECKLIST.requirements[0], id: 'R8', requirement: 'Python for ML', weight: 'preferred' },
    ],
  }
  const files: Record<string, string> = {
    [`${APPS}/acme-ai-engineer/checklist.json`]: JSON.stringify(CHECKLIST),
    [`${APPS}/beta-ml/checklist.json`]: JSON.stringify(beta),
    [TAXONOMY]: JSON.stringify(taxonomy),
  }
  engineFs(on, files)
  on('command.register', () => ({ value: { command: 'apply' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('clock.every', () => ({ deny: 'no timers in this test' }))
  on('clock.after', () => ({ value: undefined }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))

  await $.session.start({ cwd: '/ws', surface: 'desktop', isInteractive: true })
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  await ui.press({ key: 'tab-skills' })
  // Azure is asked by two jobs but listed once, and one of them requires it.
  expect(await ui.find({ type: 'Text', text: /Microsoft Azure/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /Must have/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /required by 1 of 2 jobs/ })).toBeDefined()
  // Python is covered, with its evidence shown, in the "have it" section.
  expect(await ui.find({ type: 'Text', text: /I have it/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /Acme Corp: Python optimization/ })).toBeDefined()
  // The missing skill's box starts with the reason the analysis recorded,
  // but nothing is written until the user presses save.
  const box = (await ui.find({ type: 'Input', key: 'skill-note-skill:Microsoft Azure' })) as any
  expect(box).toBeDefined()
  expect(JSON.stringify(box)).toContain('No Azure in the evidence.')
  expect(json(files[`${APPS}/beta-ml/checklist.json`]).requirements[0].note).toBe('')

  // The category filter narrows the list.
  await ui.select({ key: 'skill-category', value: 'Cloud & platforms' })
  expect(await ui.find({ type: 'Text', text: /Acme Corp: Python optimization/ })).toBeUndefined()
  expect(await ui.find({ type: 'Text', text: /Microsoft Azure/ })).toBeDefined()

  await ui.select({ key: 'skill-status-skill:Microsoft Azure', value: 'partial' })
  for (let i = 0; i < 50; i++) {
    if (
      json(files[`${APPS}/acme-ai-engineer/checklist.json`]).requirements[1].status === 'partial' &&
      json(files[`${APPS}/beta-ml/checklist.json`]).requirements[0].status === 'partial'
    )
      break
    await ui.find({ type: 'Text' })
  }
  expect(json(files[`${APPS}/acme-ai-engineer/checklist.json`]).requirements[1].status).toBe('partial')
  expect(json(files[`${APPS}/beta-ml/checklist.json`]).requirements[0].status).toBe('partial')
  await ui.unmount()
})

test('the skills view leaves submitted jobs out unless All jobs is chosen', async ($, on) => {
  const files: Record<string, string> = {
    [`${APPS}/acme-ai-engineer/checklist.json`]: JSON.stringify(CHECKLIST),
    [`${APPS}/acme-ai-engineer/state.json`]: JSON.stringify({
      schema: 'apply-state/1', state: 'submitted', needs: null, updated_at: '2026-11-11T05:00:00Z', history: [],
    }),
  }
  engineFs(on, files)
  on('command.register', () => ({ value: { command: 'apply' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('clock.every', () => ({ deny: 'no timers in this test' }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))

  await $.session.start({ cwd: '/ws', surface: 'desktop', isInteractive: true })
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  await ui.press({ key: 'tab-skills' })
  expect(await ui.find({ type: 'Text', text: /Nothing here/ })).toBeDefined()
  await ui.press({ key: 'scope-all' })
  // No taxonomy file: unnamed requirements still show, one card each.
  expect(await ui.find({ type: 'Text', text: /analyzed applications \(2\)/ })).toBeDefined()
  expect(await ui.find({ type: 'Text', text: /Production Python/ })).toBeDefined()
  await ui.unmount()
})

test('your edits are saved to the profile facts file for future jobs', async ($, on) => {
  const FACTS = '/ws/_profile/user_facts.json'
  const files: Record<string, string> = {
    [`${APPS}/acme-ai-engineer/checklist.json`]: JSON.stringify(CHECKLIST),
  }
  const toasts: string[] = []
  engineFs(on, files)
  on('command.register', () => ({ value: { command: 'apply' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('ui.toast', (_, e) => {
    toasts.push(e.text)
    return { value: undefined }
  })
  on('clock.every', () => ({ deny: 'no timers in this test' }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))

  await $.session.start({ cwd: '/ws', surface: 'desktop', isInteractive: true })
  // Nothing changed by the user yet: no facts.
  expect(files[FACTS]).toBeUndefined()

  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  await ui.press({ key: 'tab-jobs' })
  await ui.press({ key: 'job-acme-ai-engineer' })

  await ui.select({ key: 'status-R2', value: 'partial' })
  let facts = json(files[FACTS]).facts
  expect(facts).toHaveLength(1)
  expect(facts[0].id).toBe('U001')
  expect(facts[0].requirement).toBe('Azure ML')
  expect(facts[0].status).toBe('partial')
  expect(toasts.at(-1)).toContain('saved to your profile')

  await ui.input({ key: 'note-R2', text: 'Six months of Azure ML at a client' })
  facts = json(files[FACTS]).facts
  expect(facts).toHaveLength(1)
  expect(facts[0].id).toBe('U001')
  expect(facts[0].note).toBe('Six months of Azure ML at a client')
  expect(files['/ws/apply_mod/learned/edits.jsonl']).toContain('"field":"note"')

  // Putting the row back to Claude's answer forgets it.
  await ui.input({ key: 'note-R2', text: '' })
  await ui.select({ key: 'status-R2', value: 'missing' })
  expect(json(files[FACTS]).facts).toHaveLength(0)
  await ui.unmount()
})

// A plugin folder seen through the engine's fs: any path outside /ws is the plugin.
function pluginFs(on: any, files: Record<string, string>, version: { v: string }) {
  const tree: Record<string, string[]> = {
    'engine/learned': ['sites.json'],
    'engine/scripts': ['notify_user.py', 'run.sh', 'logo.png'],
    'jobhunt/config': ['sources.json', 'sources.example.json'],
    engine: ['ANALYZE.md', 'SETUP.md', 'config.json', 'skill_taxonomy.json', '.DS_Store', 'learned/', 'scripts/'],
    templates: ['FORM_INFORMATION.template.md'],
    jobhunt: ['README.md', 'config/'],
  }
  const keys = Object.keys(tree).sort((a, b) => b.length - a.length)
  const pluginKey = (path: string) => keys.find(k => path.endsWith(`/${k}`))
  const pluginFile = (path: string) => {
    for (const k of keys) {
      const at = path.lastIndexOf(`/${k}/`)
      if (at >= 0 && tree[k]?.includes(path.slice(at + k.length + 2))) return `${k}/${path.slice(at + k.length + 2)}`
    }
    return undefined
  }
  on('fs.list', (_: unknown, e: any) => {
    if (e.path.startsWith('/ws')) return { value: [] }
    const k = pluginKey(e.path)
    if (!k) return { deny: 'ENOENT' }
    return {
      value: (tree[k] ?? []).map(n =>
        n.endsWith('/')
          ? { name: n.slice(0, -1), kind: 'dir', size: 0, mtimeMs: 0, isLink: false }
          : { name: n, kind: 'file', size: 1, mtimeMs: 0, isLink: false },
      ),
    }
  })
  on('fs.read', (_: unknown, e: any) => {
    if (files[e.path] !== undefined) return { value: files[e.path] }
    const f = e.path.startsWith('/ws') ? undefined : pluginFile(e.path)
    return f ? { value: `${version.v}:${f}` } : { deny: 'ENOENT' }
  })
  on('fs.exists', (_: unknown, e: any) => ({ value: files[e.path] !== undefined }))
  on('fs.stat', (_: unknown, e: any) =>
    files[e.path] !== undefined ? { value: { kind: 'file', size: 1, mtimeMs: 1000, isLink: false } } : { deny: 'ENOENT' },
  )
  on('fs.write', (_: unknown, e: any) => {
    files[e.path] = e.text
    return { value: undefined }
  })
}

test('/apply setup installs the engine and asks Claude to run setup; /apply update keeps your files', async ($, on) => {
  const files: Record<string, string> = {}
  const version = { v: 'v1' }
  const prompts: string[] = []
  pluginFs(on, files, version)
  on('command.register', () => ({ value: { command: 'apply' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('clock.every', () => ({ deny: 'no timers in this test' }))
  on('clock.after', () => ({ value: undefined }))
  on('prompt.submit', (_, e) => {
    prompts.push(e.text)
    return { text: e.text }
  })
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  await $.session.start({ cwd: '/ws', surface: 'desktop', isInteractive: true })

  const setup = await $.command.run(cmd('setup'))
  expect(setup.text).toContain('Workspace: /ws')
  expect(files['/ws/apply_mod/ANALYZE.md']).toBe('v1:engine/ANALYZE.md')
  expect(files['/ws/apply_mod/scripts/notify_user.py']).toBe('v1:engine/scripts/notify_user.py')
  expect(files['/ws/apply_mod/scripts/run.sh']).toBe('v1:engine/scripts/run.sh')
  expect(files['/ws/apply_mod/scripts/logo.png']).toBeUndefined()
  expect(files['/ws/apply_mod/.DS_Store']).toBeUndefined()
  expect(files['/ws/apply_mod/skill_taxonomy.json']).toBe('v1:engine/skill_taxonomy.json')
  expect(files['/ws/apply_mod/templates/FORM_INFORMATION.template.md']).toBe('v1:templates/FORM_INFORMATION.template.md')
  expect(files['/ws/apply_mod/learned/sites.json']).toBe('v1:engine/learned/sites.json')
  expect(files['/ws/apply_mod/learned/sites.upstream.json']).toBe('v1:engine/learned/sites.json')
  expect(files['/ws/jobhunt/README.md']).toBe('v1:jobhunt/README.md')
  expect(files['/ws/jobhunt/config/sources.json']).toBe('v1:jobhunt/config/sources.json')
  for (let i = 0; i < 50 && prompts.length === 0; i++) await $.command.run(cmd('not a url'))
  expect(prompts[0]).toContain('/ws/apply_mod/SETUP.md')

  // The user's own files, then a newer plugin version.
  files['/ws/apply_mod/config.json'] = '{"file_prefix":"Jordan_Lee"}'
  files['/ws/apply_mod/learned/sites.json'] = 'my tips'
  files['/ws/apply_mod/skill_taxonomy.json'] = 'my taxonomy'
  files['/ws/apply_mod/learned/answers.json'] = '[]'
  files['/ws/jobhunt/config/sources.json'] = 'my sources'
  version.v = 'v2'
  const updated = await $.command.run(cmd('update'))
  expect(updated.text).toContain('Not touched')
  expect(files['/ws/apply_mod/ANALYZE.md']).toBe('v2:engine/ANALYZE.md')
  expect(files['/ws/apply_mod/config.json']).toBe('{"file_prefix":"Jordan_Lee"}')
  expect(files['/ws/apply_mod/learned/sites.json']).toBe('my tips')
  expect(files['/ws/apply_mod/learned/sites.upstream.json']).toBe('v2:engine/learned/sites.json')
  expect(files['/ws/apply_mod/skill_taxonomy.json']).toBe('my taxonomy')
  expect(files['/ws/apply_mod/learned/answers.json']).toBe('[]')
  expect(files['/ws/jobhunt/config/sources.json']).toBe('my sources')
  expect(files['/ws/jobhunt/config/sources.example.json']).toBe('v2:jobhunt/config/sources.example.json')
})

test('the pane offers Set up now before setup, and pressing it installs the engine', async ($, on) => {
  const files: Record<string, string> = {}
  pluginFs(on, files, { v: 'v1' })
  on('command.register', () => ({ value: { command: 'apply' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('clock.every', () => ({ deny: 'no timers in this test' }))
  on('clock.after', () => ({ value: undefined }))
  on('prompt.submit', (_, e) => ({ text: e.text }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  await $.session.start({ cwd: '/ws', surface: 'desktop', isInteractive: true })

  const opened = await $.command.run(cmd(''))
  expect(opened.text).toContain('/apply setup')
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  await ui.press({ key: 'setup-now' })
  expect(files['/ws/apply_mod/SETUP.md']).toBe('v1:engine/SETUP.md')
  await ui.unmount()
})

test('the workspace option wins over the start folder, and file_prefix names the documents', { options: { workspace: '/ws' } }, async ($, on) => {
  const files: Record<string, string> = {
    '/ws/apply_mod/config.json': JSON.stringify({ file_prefix: 'Jordan_Lee' }),
    [`${APPS}/acme-ai-engineer/checklist.json`]: JSON.stringify(CHECKLIST),
    [`${APPS}/acme-ai-engineer/Jordan_Lee_Resume.pdf`]: 'pdf',
  }
  const prompts: string[] = []
  engineFs(on, files)
  on('command.register', () => ({ value: { command: 'apply' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('clock.every', () => ({ deny: 'no timers in this test' }))
  on('clock.after', () => ({ value: undefined }))
  on('prompt.submit', (_, e) => {
    prompts.push(e.text)
    return { text: e.text }
  })
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  await $.session.start({ cwd: '/elsewhere', surface: 'desktop', isInteractive: true })

  const result = await $.command.run(cmd('https://example.com/job'))
  expect(result.text).toContain('Analyzing')
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  expect(await ui.find({ type: 'Button', key: 'setup-now' })).toBeUndefined()
  await ui.press({ key: 'tab-jobs' })
  await ui.press({ key: 'job-acme-ai-engineer' })
  expect(await ui.find({ type: 'Button', text: /Rewrite documents/ })).toBeDefined()
  for (let i = 0; i < 50 && prompts.length === 0; i++) await ui.find({ type: 'Text' })
  expect(prompts[0]).toContain('/ws/apply_mod/ANALYZE.md')
  await ui.unmount()
})

function needsYouFiles(): Record<string, string> {
  return {
    [`${APPS}/acme-ai-engineer/checklist.json`]: JSON.stringify(CHECKLIST),
    [`${APPS}/acme-ai-engineer/state.json`]: JSON.stringify({
      schema: 'apply-state/1',
      state: 'needs_you',
      needs: 'Solve the CAPTCHA in the open tab.',
      apply_url: 'https://acme.example/apply?jobId=12345',
      updated_at: '2026-11-11T05:00:00Z',
      history: [],
    }),
  }
}

test('Open page uses the default browser on Linux', async ($, on) => {
  const runs: string[][] = []
  const toasts: string[] = []
  engineFs(on, needsYouFiles())
  on('command.register', () => ({ value: { command: 'apply' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('ui.toast', (_, e) => {
    toasts.push(e.text)
    return { value: undefined }
  })
  on('clock.every', () => ({ deny: 'no timers in this test' }))
  on('session.info', () => ({ value: { transcriptPath: '/tmp/t.jsonl', platform: 'linux', isHosted: false } }))
  on('process.run', (_, e) => {
    runs.push([...e.argv])
    return ran(0)
  })
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  await $.session.start({ cwd: '/ws', surface: 'desktop', isInteractive: true })
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })
  await ui.press({ key: 'todo-page-acme-ai-engineer' })
  expect(runs).toEqual([['xdg-open', 'https://acme.example/apply?jobId=12345']])
  expect(toasts.at(-1)).toContain('default browser')
  await ui.unmount()
})

test('Open page focuses the matching Chrome tab on macOS, and falls back to the default browser', async ($, on) => {
  const runs: string[][] = []
  let isChromeScriptable = true
  engineFs(on, needsYouFiles())
  on('command.register', () => ({ value: { command: 'apply' } }))
  on('ui.open', () => ({ value: { isPlaced: true } }))
  on('ui.toast', () => ({ value: undefined }))
  on('clock.every', () => ({ deny: 'no timers in this test' }))
  on('session.info', () => ({ value: { transcriptPath: '/tmp/t.jsonl', platform: 'macos', isHosted: false } }))
  on('process.run', (_, e) => {
    runs.push([...e.argv])
    if (e.argv[0] === 'osascript' && !isChromeScriptable) return ran(1, '', 'no Chrome')
    if (e.argv[0] === 'osascript' && String(e.argv[2]).includes('repeat with w in windows'))
      return ran(0, '1|1|https://other.example/\n2|3|https://acme.example/apply?jobId=12345&step=2\n')
    return ran(0)
  })
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  await $.session.start({ cwd: '/ws', surface: 'desktop', isInteractive: true })
  const ui = await $.ui.mount({ ...PANE, surface: 'desktop' })

  await ui.press({ key: 'todo-page-acme-ai-engineer' })
  expect(runs).toHaveLength(2)
  expect(runs[1]?.[2]).toContain('set active tab index of window 2 to 3')

  runs.length = 0
  isChromeScriptable = false
  await ui.press({ key: 'todo-page-acme-ai-engineer' })
  expect(runs.at(-1)).toEqual(['open', 'https://acme.example/apply?jobId=12345'])
  await ui.unmount()
})
