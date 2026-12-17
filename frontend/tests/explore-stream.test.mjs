import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { createExploreStore, createSSEParser } from '../src/lib/explore.js'

// The backend's real SSE transcript for a fresh Explore start, from
// backend/app/explore/stream.py's fixture. It carries the start session, the provisional and
// final plans, live status/source events, the updated session, tokens, meta, done and visual.
const transcript = readFileSync(new URL('./fixtures/explore-stream.txt', import.meta.url), 'utf8')
const SESSION_ID = '22222222-2222-2222-2222-222222222222'
const VIEW_ID = '11111111-1111-1111-1111-111111111111'

function parseChunks(text, onEvent, chunkSize = 37) {
  const parser = createSSEParser(onEvent)
  for (let i = 0; i < text.length; i += chunkSize) parser.push(text.slice(i, i + chunkSize))
  parser.flush()
}

function transcriptTransport(text, observe) {
  const calls = { profile: 0, start: [], step: [], prefs: [] }
  const feed = async (source, onEvent, signal) => {
    const parser = createSSEParser((type, payload) => {
      onEvent(type, payload)
      observe?.(type, payload)
    })
    for (let i = 0; i < source.length; i += 41) {
      if (signal?.aborted) return
      parser.push(source.slice(i, i + 41))
      await Promise.resolve()
    }
    parser.flush()
  }
  return {
    calls,
    async profile() {
      calls.profile += 1
      return { prefs: { visual: true, depth: 'balanced', pace: 'steady', known: [] }, has_prefs: true }
    },
    async sessions() {
      return []
    },
    async session() {
      return { session: null, views: [] }
    },
    async start(params, onEvent, signal) {
      calls.start.push(params)
      await feed(text, onEvent, signal)
    },
    async step(params, onEvent, signal) {
      calls.step.push(params)
      await feed(text, onEvent, signal)
    },
    async prefs(prefs) {
      calls.prefs.push(prefs)
      return { prefs: { ...prefs } }
    },
    async known({ view_id, known }) {
      return { view: { id: view_id, known } }
    },
    async remove() {
      return { ok: true }
    },
  }
}

test('the real backend transcript parses into its session, plans, tokens and final visual', () => {
  const events = []
  parseChunks(transcript, (type, payload) => events.push({ type, ...payload }))
  assert.deepEqual(
    events.map((event) => event.type),
    [
      'session',
      'plan',
      'status',
      'status',
      'status',
      'source',
      'plan',
      'session',
      'token',
      'token',
      'token',
      'meta',
      'done',
      'visual',
    ],
  )

  const sessionStart = events[0].session
  assert.equal(sessionStart.id, SESSION_ID)
  assert.equal(sessionStart.topic, 'neuroscience')
  assert.deepEqual(sessionStart.regions, [])
  assert.deepEqual(sessionStart.trail, [VIEW_ID])

  const plans = events.filter((event) => event.type === 'plan')
  assert.equal(plans.length, 2)
  assert.equal(plans[0].view.provisional, true)
  assert.equal(plans[0].view.id, VIEW_ID)
  assert.equal(plans[0].view.title, 'neuroscience')
  assert.equal(plans[0].view.icon, '')
  assert.equal(plans[0].view.region, '')
  assert.equal(plans[1].view.id, VIEW_ID)
  assert.equal(plans[1].view.provisional, false)
  assert.equal(plans[1].view.title, 'How neurons talk')
  assert.equal(plans[1].view.icon, 'brain')
  assert.equal(plans[1].view.region, 'cells')

  const sessionFinal = events[7].session
  assert.equal(sessionFinal.id, SESSION_ID)
  assert.deepEqual(
    sessionFinal.regions.map((region) => region.id),
    ['molecules', 'cells', 'circuits', 'behaviour'],
  )
  assert.deepEqual(sessionFinal.trail, [VIEW_ID])

  const sources = events.filter((event) => event.type === 'source')
  assert.equal(sources.length, 1)
  assert.equal(sources[0].source.url, 'https://example.com/paper')

  const tokens = events.filter((event) => event.type === 'token')
  const streamedSource = tokens.map((event) => event.text).join('')
  const done = events.find((event) => event.type === 'done').view
  assert.equal(done.id, VIEW_ID)
  assert.equal(done.source, streamedSource)
  assert.equal(done.title, 'How neurons talk')

  const visual = events.find((event) => event.type === 'visual').view
  assert.equal(visual.id, VIEW_ID)
  assert.match(visual.source, /<svg\b/)
  assert.notEqual(visual.source, done.source)
})

test('explore store applies the real transcript session, trail, header updates and final view', async () => {
  let store
  const headers = []
  const transport = transcriptTransport(transcript, (type, data) => {
    if (type !== 'plan') return
    const view = store.state.views[data.view.id]
    headers.push({
      provisional: data.view.provisional,
      id: store.state.viewId,
      title: view?.title,
      icon: view?.icon,
      region: view?.region,
    })
  })
  store = createExploreStore(transport, { slowMs: 0, errorMs: 0 })
  await store.loadProfile()
  assert.equal(store.state.hasPrefs, true)
  assert.equal(store.state.prefs.depth, 'balanced')
  await store.startTopic('neuroscience', store.state.prefs)

  assert.equal(transport.calls.start.length, 1)
  assert.equal(transport.calls.start[0].topic, 'neuroscience')
  assert.deepEqual(headers, [
    { provisional: true, id: VIEW_ID, title: 'neuroscience', icon: '', region: '' },
    { provisional: false, id: VIEW_ID, title: 'How neurons talk', icon: 'brain', region: 'cells' },
  ])

  assert.equal(store.state.streaming, false)
  assert.equal(store.state.error, '')
  assert.equal(store.state.status, '')
  assert.equal(store.state.session.id, SESSION_ID)
  assert.equal(store.state.session.topic, 'neuroscience')
  assert.deepEqual(
    store.state.session.regions.map((region) => region.id),
    ['molecules', 'cells', 'circuits', 'behaviour'],
  )
  assert.deepEqual(store.state.session.trail, [VIEW_ID])
  assert.equal(store.state.viewId, VIEW_ID)
  assert.deepEqual(store.state.history, [VIEW_ID])
  assert.equal(store.state.index, 0)
  assert.deepEqual(
    store.trailViews.map((view) => view.id),
    [VIEW_ID],
  )

  const view = store.state.views[VIEW_ID]
  assert.equal(view.title, 'How neurons talk')
  assert.equal(view.icon, 'brain')
  assert.equal(view.region, 'cells')
  assert.equal(view.summary, 'Signals cross the synapse.')
  assert.match(view.source, /<svg\b/)
  assert.ok(view.source.includes('class=\\"diagram-part\\"'))
  assert.equal(view.sources[0].url, 'https://example.com/paper')
  assert.equal(view.related[0].title, 'Glia')
  assert.equal(view.ghosts[0].title, 'Dopamine')
  assert.equal(view.known, false)
  assert.equal(view._streaming, false)
  assert.equal(store.currentSource, view.source)
  assert.equal(store.currentSources.length, 1)
  assert.equal(store.currentRelated[0].title, 'Glia')
  assert.equal(store.currentGhosts[0].title, 'Dopamine')
})

test('an in-place asked final plan drops the provisional new view and its trail/history slot', async () => {
  const baseSession = {
    id: 'sess-1',
    topic: 'neuroscience',
    regions: [{ id: 'cells', title: 'Cells', icon: 'brain' }],
    prefs: {},
    trail: ['v1'],
    created_at: '2026-12-16T10:00:00Z',
  }
  const v1 = {
    id: 'v1',
    session_id: 'sess-1',
    parent_id: null,
    edge: 'start',
    title: 'How neurons talk',
    icon: 'brain',
    region: 'cells',
    summary: 'One.',
    source: 'root = Page([t])\nt = Text("Old.")',
    sources: [],
    related: [],
    ghosts: [],
    known: false,
    position: null,
  }
  const v2 = {
    id: 'v2',
    session_id: 'sess-1',
    parent_id: 'v1',
    edge: 'deeper',
    title: 'Inside a neuron',
    icon: 'brain',
    region: 'cells',
    summary: 'Two.',
    source: 'root = Page([t])\nt = Text("Inside.")',
    sources: [],
    related: [],
    ghosts: [],
    known: false,
    position: null,
  }
  const v2Asked = {
    ...v2,
    title: 'Inside a neuron, in place',
    summary: 'Updated.',
    source: 'root = Page([t])\nt = Text("Inside. With calcium.")',
    sources: [{ title: 'A real paper', url: 'https://example.com/paper', kind: 'paper', via: 'exa' }],
    related: [{ title: 'Glia', icon: 'brain', relation: 'part_of' }],
    ghosts: [{ title: 'Dopamine', icon: 'flask', region: 'cells', relation: 'related', from: 'v2' }],
  }

  let store
  const askedSnapshots = []
  const transport = {
    async profile() {
      return { prefs: {}, has_prefs: true }
    },
    async sessions() {
      return []
    },
    async session() {
      return { session: null, views: [] }
    },
    async start(params, onEvent) {
      onEvent('session', { type: 'session', session: baseSession })
      onEvent('plan', {
        type: 'plan',
        view: { id: 'v1', title: 'How neurons talk', icon: 'brain', region: 'cells', parent_id: null, edge: 'start', provisional: false },
      })
      onEvent('token', { type: 'token', text: v1.source })
      onEvent('meta', { type: 'meta', related: [], ghosts: [], summary: 'One.' })
      onEvent('done', { type: 'done', view: v1 })
    },
    async step(params, onEvent) {
      if (params.gesture === 'deeper') {
        onEvent('plan', {
          type: 'plan',
          view: { id: 'v2', title: 'deeper', icon: '', region: '', parent_id: 'v1', edge: 'deeper', provisional: true },
        })
        onEvent('plan', {
          type: 'plan',
          view: { id: 'v2', title: 'Inside a neuron', icon: 'brain', region: 'cells', parent_id: 'v1', edge: 'deeper', provisional: false },
        })
        onEvent('token', { type: 'token', text: v2.source })
        onEvent('meta', { type: 'meta', related: [], ghosts: [], summary: 'Two.' })
        onEvent('done', { type: 'done', view: v2 })
        return
      }
      if (params.gesture === 'asked') {
        const emit = (type, data) => {
          onEvent(type, data)
          if (type === 'plan') {
            const current = store.state.views[store.state.viewId]
            askedSnapshots.push({
              planId: data.view.id,
              provisional: data.view.provisional,
              viewId: store.state.viewId,
              title: current?.title,
              icon: current?.icon,
              region: current?.region,
              views: Object.keys(store.state.views).sort(),
              history: [...store.state.history],
              index: store.state.index,
              trail: [...store.state.session.trail],
            })
          }
        }
        emit('plan', {
          type: 'plan',
          view: { id: 'v3', title: 'Add calcium', icon: 'brain', region: 'cells', parent_id: 'v2', edge: 'asked', provisional: true },
        })
        emit('status', { type: 'status', text: 'Reading sources' })
        emit('source', { type: 'source', source: v2Asked.sources[0] })
        // The orchestrator chose the current view: the final plan carries v2's id, not v3's.
        emit('plan', {
          type: 'plan',
          view: { id: 'v2', title: 'Inside a neuron, in place', icon: 'brain', region: 'cells', parent_id: 'v1', edge: 'deeper', provisional: false },
        })
        emit('token', { type: 'token', text: v2Asked.source })
        emit('meta', { type: 'meta', related: v2Asked.related, ghosts: v2Asked.ghosts, summary: v2Asked.summary })
        emit('done', { type: 'done', view: v2Asked })
        return
      }
      throw new Error(`unexpected gesture ${params.gesture}`)
    },
    async prefs(prefs) {
      return { prefs: { ...prefs } }
    },
    async known({ view_id, known }) {
      return { view: { id: view_id, known } }
    },
    async remove() {
      return { ok: true }
    },
  }

  store = createExploreStore(transport, { slowMs: 0, errorMs: 0 })
  await store.startTopic('neuroscience')
  await store.step({ gesture: 'deeper' })
  assert.deepEqual(store.state.history, ['v1', 'v2'])
  assert.deepEqual(store.state.session.trail, ['v1', 'v2'])
  assert.equal(store.state.viewId, 'v2')

  await store.step({ gesture: 'asked', text: 'Add calcium' })

  assert.equal(askedSnapshots.length, 2)
  assert.deepEqual(askedSnapshots[0], {
    planId: 'v3',
    provisional: true,
    viewId: 'v3',
    title: 'Add calcium',
    icon: 'brain',
    region: 'cells',
    views: ['v1', 'v2', 'v3'],
    history: ['v1', 'v2', 'v3'],
    index: 2,
    trail: ['v1', 'v2', 'v3'],
  })
  assert.deepEqual(askedSnapshots[1], {
    planId: 'v2',
    provisional: false,
    viewId: 'v2',
    title: 'Inside a neuron, in place',
    icon: 'brain',
    region: 'cells',
    views: ['v1', 'v2'],
    history: ['v1', 'v2'],
    index: 1,
    trail: ['v1', 'v2'],
  })

  assert.equal(store.state.streaming, false)
  assert.equal(store.state.error, '')
  assert.equal(store.state.status, '')
  assert.equal(store.state.live, null)
  assert.equal(store.state.viewId, 'v2')
  assert.equal(store.state.views.v3, undefined)
  assert.deepEqual(store.state.session.trail, ['v1', 'v2'])
  assert.deepEqual(store.state.history, ['v1', 'v2'])
  assert.equal(store.state.index, 1)
  assert.equal(store.canBack, true)
  assert.equal(store.canForward, false)

  const view = store.state.views.v2
  assert.equal(view.title, 'Inside a neuron, in place')
  assert.equal(view.icon, 'brain')
  assert.equal(view.region, 'cells')
  assert.equal(view.summary, 'Updated.')
  assert.equal(view.source, v2Asked.source)
  assert.equal(view.sources.length, 1)
  assert.equal(view.related[0].title, 'Glia')
  assert.equal(view.ghosts[0].title, 'Dopamine')
  assert.equal(view._streaming, false)
  assert.equal(store.currentSource, v2Asked.source)
  assert.equal(store.currentSources.length, 1)

  store.back()
  assert.equal(store.state.viewId, 'v1')
  store.forward()
  assert.equal(store.state.viewId, 'v2')
})

test('an error event restores the last good view and shows the message briefly', async () => {
  const goodView = {
    id: 'good',
    session_id: 'sess-1',
    title: 'Good view',
    icon: 'brain',
    region: 'cells',
    summary: '',
    source: 'root = Page([t])\nt = Text("Good.")',
    sources: [],
    related: [],
    ghosts: [],
    known: false,
    position: null,
  }
  const baseSession = {
    id: 'sess-1',
    topic: 'neuroscience',
    regions: [{ id: 'cells', title: 'Cells', icon: 'brain' }],
    prefs: {},
    trail: ['good'],
    created_at: '2026-12-16T10:00:00Z',
  }
  const transport = {
    async profile() {
      return { prefs: {}, has_prefs: true }
    },
    async start(params, onEvent) {
      onEvent('session', { type: 'session', session: baseSession })
      onEvent('plan', { type: 'plan', view: { id: 'good', title: 'Good view', icon: 'brain', region: 'cells', parent_id: null, edge: 'start', provisional: false } })
      onEvent('done', { type: 'done', view: goodView })
    },
    async step(params, onEvent) {
      onEvent('plan', { type: 'plan', view: { id: 'bad', title: 'Bad view', icon: '', region: '', parent_id: 'good', edge: 'deeper', provisional: true } })
      onEvent('error', { type: 'error', message: 'Explore could not build this view.' })
    },
  }
  const store = createExploreStore(transport, { slowMs: 0, errorMs: 15 })
  await store.startTopic('neuroscience')
  assert.equal(store.state.viewId, 'good')
  await store.step({ gesture: 'deeper' })
  assert.equal(store.state.streaming, false)
  assert.equal(store.state.viewId, 'good')
  assert.equal(store.state.views.good.title, 'Good view')
  assert.equal(store.state.views.bad, undefined)
  assert.deepEqual(store.state.session.trail, ['good'])
  assert.equal(store.state.error, 'Explore could not build this view.')
  await new Promise((resolve) => setTimeout(resolve, 30))
  assert.equal(store.state.error, '')
})

test('after 10 seconds without a token the last good view stays visible with the status', async () => {
  const goodView = {
    id: 'good',
    session_id: 'sess-1',
    title: 'Good view',
    icon: 'brain',
    region: 'cells',
    summary: '',
    source: 'root = Page([t])\nt = Text("Good.")',
    sources: [],
    related: [],
    ghosts: [],
    known: false,
    position: null,
  }
  const baseSession = {
    id: 'sess-1',
    topic: 'neuroscience',
    regions: [],
    prefs: {},
    trail: ['good'],
    created_at: '2026-12-16T10:00:00Z',
  }
  let release
  const stuck = new Promise((resolve) => (release = resolve))
  const transport = {
    async profile() {
      return { prefs: {}, has_prefs: true }
    },
    async start(params, onEvent) {
      onEvent('session', { type: 'session', session: baseSession })
      onEvent('plan', { type: 'plan', view: { id: 'good', title: 'Good view', icon: 'brain', region: 'cells', parent_id: null, edge: 'start', provisional: false } })
      onEvent('done', { type: 'done', view: goodView })
    },
    async step(params, onEvent) {
      onEvent('plan', { type: 'plan', view: { id: 'slow', title: 'Slow view', icon: '', region: '', parent_id: 'good', edge: 'deeper', provisional: true } })
      onEvent('status', { type: 'status', text: 'Searching recent papers' })
      await stuck
    },
  }
  const store = createExploreStore(transport, { slowMs: 20, errorMs: 0 })
  await store.startTopic('neuroscience')
  const pending = store.step({ gesture: 'deeper' })
  await new Promise((resolve) => setTimeout(resolve, 50))
  assert.equal(store.state.streaming, true)
  assert.equal(store.state.viewId, 'slow')
  assert.equal(store.currentView.id, 'good')
  assert.equal(store.currentSource, goodView.source)
  assert.equal(store.state.status, 'Searching recent papers')
  store.abort()
  release()
  await pending
  assert.equal(store.state.viewId, 'good')
  assert.equal(store.state.views.slow, undefined)
  assert.deepEqual(store.state.session.trail, ['good'])
})

test('a transport error after done keeps the saved view', async () => {
  const baseSession = {
    id: 'sess-1',
    topic: 'neuroscience',
    regions: [],
    prefs: {},
    trail: ['good'],
    created_at: '2026-12-16T10:00:00Z',
  }
  const goodView = {
    id: 'good',
    session_id: 'sess-1',
    parent_id: null,
    edge: 'start',
    title: 'Saved view',
    icon: 'brain',
    region: 'cells',
    summary: 'Saved.',
    source: 'root = Page([t])\nt = Text("Saved.")',
    sources: [],
    related: [],
    ghosts: [],
    known: false,
    position: null,
  }
  const transport = {
    async profile() {
      return { prefs: {}, has_prefs: true }
    },
    async sessions() {
      return []
    },
    async start(params, onEvent) {
      onEvent('session', { type: 'session', session: baseSession })
      onEvent('plan', {
        type: 'plan',
        view: { id: 'good', title: 'Saved view', icon: 'brain', region: 'cells', parent_id: null, edge: 'start', provisional: false },
      })
      onEvent('token', { type: 'token', text: goodView.source })
      onEvent('done', { type: 'done', view: goodView })
      throw new Error('connection dropped during the visual pass')
    },
    async step() {},
    async prefs(prefs) {
      return { prefs }
    },
    async known({ view_id, known }) {
      return { view: { id: view_id, known } }
    },
    async remove() {
      return { ok: true }
    },
  }
  const store = createExploreStore(transport, { slowMs: 0, errorMs: 0 })
  await store.startTopic('neuroscience')

  assert.equal(store.state.streaming, false)
  assert.equal(store.state.error, '')
  assert.equal(store.state.session.id, 'sess-1')
  assert.equal(store.state.viewId, 'good')
  assert.equal(store.state.views.good.title, 'Saved view')
  assert.equal(store.currentSource, goodView.source)
  assert.deepEqual(store.state.session.trail, ['good'])
  assert.equal(store.state.views.good._streaming, false)
})

test('a reset event clears the live source and keeps the header and skeleton', async () => {
  const baseSession = {
    id: 'sess-1',
    topic: 'Neuroscience',
    regions: [],
    prefs: {},
    trail: ['v1'],
    created_at: '2026-12-16T10:00:00Z',
  }
  const v1 = {
    id: 'v1',
    session_id: 'sess-1',
    parent_id: null,
    edge: 'start',
    title: 'Start',
    icon: 'brain',
    region: 'cells',
    summary: '',
    source: 'root = Page([lead])\nlead = Text("Start.")',
    sources: [],
    related: [],
    ghosts: [],
    known: false,
    position: null,
  }
  const v2 = {
    ...v1,
    id: 'v2',
    parent_id: 'v1',
    edge: 'deeper',
    title: 'Deeper',
    source: 'root = Page([lead])\nlead = Text("Fresh.")',
  }
  let afterReset = null
  let store
  const transport = {
    async profile() {
      return { prefs: {}, has_prefs: true }
    },
    async sessions() {
      return []
    },
    async session() {
      return { session: baseSession, views: [v1] }
    },
    async step(params, onEvent) {
      onEvent('plan', {
        type: 'plan',
        view: { id: 'v2', title: 'Deeper', icon: '', region: '', parent_id: 'v1', edge: 'deeper', provisional: true },
      })
      onEvent('token', { type: 'token', text: 'root = Page([lead])\nlead = Text("Hal' })
      onEvent('reset', { type: 'reset' })
      afterReset = {
        source: store.currentSource,
        viewId: store.state.viewId,
        title: store.state.views.v2?.title,
        streaming: store.state.streaming,
      }
      onEvent('token', { type: 'token', text: v2.source })
      onEvent('meta', { type: 'meta', related: [], ghosts: [], summary: '' })
      onEvent('done', { type: 'done', view: v2 })
    },
    async prefs(prefs) {
      return { prefs }
    },
    async known({ view_id, known }) {
      return { view: { id: view_id, known } }
    },
    async remove() {
      return { ok: true }
    },
  }
  store = createExploreStore(transport, { slowMs: 0, errorMs: 0 })
  await store.loadSession('sess-1')
  await store.step({ gesture: 'deeper' })

  assert.deepEqual(afterReset, {
    source: '',
    viewId: 'v2',
    title: 'Deeper',
    streaming: true,
  })
  assert.equal(store.currentSource, v2.source)
  assert.equal(store.state.views.v2._streaming, false)
})


test('done unlocks the view while a late update still lands on the saved view', async () => {
  const session = {
    id: 'sess-1',
    topic: 'Neuroscience',
    regions: [],
    prefs: {},
    trail: ['v1'],
    created_at: '2026-12-16T10:00:00Z',
  }
  const view = {
    id: 'v1',
    session_id: 'sess-1',
    parent_id: null,
    edge: 'start',
    title: 'View',
    icon: 'brain',
    region: 'cells',
    summary: '',
    source: 'root = Page([t])\nt = Text("Hi.")',
    sources: [],
    related: [],
    ghosts: [],
    known: false,
    position: null,
  }
  let release
  const gate = new Promise((resolve) => (release = resolve))
  let store
  const transport = {
    async profile() {
      return { prefs: {}, has_prefs: true }
    },
    async sessions() {
      return []
    },
    async session() {
      return { session, views: [view] }
    },
    async step(params, onEvent) {
      onEvent('plan', {
        type: 'plan',
        view: { id: 'v1', title: 'View', icon: 'brain', region: 'cells', provisional: false },
      })
      onEvent('token', { type: 'token', text: view.source })
      onEvent('meta', { type: 'meta', related: [], ghosts: [], summary: '' })
      onEvent('done', { type: 'done', view })
      await gate
      onEvent('update', {
        type: 'update',
        view: { ...view, sources: [{ title: 'Late', url: 'https://example.com/late', kind: 'web' }] },
      })
    },
    async prefs(prefs) {
      return { prefs }
    },
    async known({ view_id, known }) {
      return { view: { id: view_id, known } }
    },
    async remove() {
      return { ok: true }
    },
  }
  store = createExploreStore(transport, { slowMs: 0, errorMs: 0 })
  await store.loadSession('sess-1')
  const pending = store.step({ gesture: 'rewrite', piece: { kind: 'block', ref: 't', text: 'Hi.' } })
  await Promise.resolve()
  await Promise.resolve()
  assert.equal(store.state.streaming, false)
  assert.equal(store.state.views.v1.source, view.source)
  release()
  await pending
  assert.equal(store.state.streaming, false)
  assert.equal(store.state.views.v1.sources[0].title, 'Late')
  assert.equal(store.currentSources[0].url, 'https://example.com/late')
})
