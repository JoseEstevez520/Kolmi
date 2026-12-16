import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import test from 'node:test'
import { createExploreStore, createSSEParser } from '../src/lib/explore.js'

// The backend's official fixture is not on origin/explore/core-backend yet, so this transcript
// is built from contract v2 and the event shapes in backend/app/explore/stream.py: two session
// events, a provisional then final plan, live status/source events, tokens, meta, done, visual.
const transcript = readFileSync(new URL('./fixtures/explore-stream-v2.txt', import.meta.url), 'utf8')

function parseChunks(text, onEvent, chunkSize = 37) {
  const parser = createSSEParser(onEvent)
  for (let i = 0; i < text.length; i += chunkSize) parser.push(text.slice(i, i + chunkSize))
  parser.flush()
}

function transcriptTransport(text) {
  const calls = { profile: 0, start: [], step: [], prefs: [] }
  const feed = async (source, onEvent, signal) => {
    const parser = createSSEParser(onEvent)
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

test('contract v2 transcript yields the v2 event order', () => {
  const events = []
  parseChunks(transcript, (type, payload) => events.push({ type, ...payload }))
  assert.deepEqual(
    events.map((event) => event.type),
    ['session', 'plan', 'status', 'source', 'status', 'plan', 'session', 'token', 'token', 'token', 'meta', 'done', 'visual'],
  )
  const plans = events.filter((event) => event.type === 'plan')
  assert.equal(plans[0].view.provisional, true)
  assert.equal(plans[0].view.id, plans[1].view.id)
  assert.equal(plans[1].view.provisional, false)
  assert.equal(plans[0].view.title, 'neuroscience')
  assert.equal(plans[1].view.title, 'How neurons talk')
  assert.deepEqual(events[0].session.regions, [])
  assert.equal(events[6].session.regions.length, 4)
})

test('explore store applies session, trail, view and the in-place visual swap', async () => {
  const transport = transcriptTransport(transcript)
  const store = createExploreStore(transport, { slowMs: 0, errorMs: 0 })
  await store.loadProfile()
  assert.equal(store.state.hasPrefs, true)
  assert.equal(store.state.prefs.depth, 'balanced')
  await store.startTopic('neuroscience', store.state.prefs)

  assert.equal(transport.calls.start.length, 1)
  assert.equal(transport.calls.start[0].topic, 'neuroscience')
  assert.equal(store.state.streaming, false)
  assert.equal(store.state.error, '')
  assert.equal(store.state.status, '')
  assert.equal(store.state.session.id, 'sess-1')
  assert.equal(store.state.session.topic, 'neuroscience')
  assert.deepEqual(
    store.state.session.regions.map((region) => region.id),
    ['molecules', 'cells', 'circuits', 'behaviour'],
  )
  assert.deepEqual(store.state.session.trail, ['v1'])
  assert.equal(store.state.viewId, 'v1')
  assert.deepEqual(store.state.history, ['v1'])
  const view = store.state.views.v1
  assert.ok(view)
  assert.equal(view.title, 'How neurons talk')
  assert.equal(view.icon, 'brain')
  assert.equal(view.region, 'cells')
  assert.match(view.source, /<svg\b/)
  assert.equal(view.sources[0].url, 'https://example.com/paper')
  assert.equal(view.related[0].title, 'Glia')
  assert.equal(view.known, false)
  assert.equal(store.currentSource, view.source)
  assert.equal(store.currentSources.length, 1)
  assert.equal(store.currentRelated[0].title, 'Glia')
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
