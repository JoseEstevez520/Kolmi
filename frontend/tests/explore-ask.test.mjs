import assert from 'node:assert/strict'
import test from 'node:test'
import { createExploreStore } from '../src/lib/explore.js'
import { createFixtureTransport } from '../src/lib/explore-fixtures.js'

test('an ask on the focused view is available and disappears when the view is left', async () => {
  const transport = createFixtureTransport({ tick: 0, statusTick: 0, visualTick: 0 })
  const store = createExploreStore(transport, { slowMs: 0, errorMs: 0 })
  await store.loadSession('fixture-neuro')
  store.openView('v-neuro')

  assert.equal(store.currentAsk.piece, 'lead')
  assert.equal(store.currentAsk.axis, 'density')
  assert.equal(store.currentAsk.prompt, 'Less text here?')
  assert.deepEqual(
    store.currentAsk.options.map((option) => option.label),
    ['Less', 'More'],
  )

  store.openView('v-neuron')
  assert.equal(store.currentAsk, null)
  store.openView('v-neuro')
  assert.equal(store.currentAsk, null)
})

test('answering an ask rewrites that piece, updates prefs and marks the ask answered', async () => {
  const transport = createFixtureTransport({ tick: 0, statusTick: 0, visualTick: 0 })
  const store = createExploreStore(transport, { slowMs: 0, errorMs: 0 })
  await store.loadSession('fixture-neuro')
  store.openView('v-neuro')
  const steps = []
  const original = transport.step
  transport.step = (params, onEvent, signal) => {
    steps.push(params)
    return original(params, onEvent, signal)
  }

  const ask = store.currentAsk
  await store.answerAsk(ask.options[0])

  assert.equal(steps.length, 1)
  assert.equal(steps[0].gesture, 'rewrite')
  assert.equal(steps[0].piece.kind, 'block')
  assert.equal(steps[0].piece.ref, 'lead')
  assert.deepEqual(steps[0].answer, { value: 'concise' })
  assert.equal(store.state.prefs.density, 'concise')
  assert.equal(store.currentView.ask.answered, true)
  assert.equal(store.currentAsk, null)
  assert.match(store.currentSource, /^lead = Text\(/m)
})

test('a meta event attaches an ask to the live view', async () => {
  const baseSession = {
    id: 'sess-1',
    topic: 'Neuroscience',
    regions: [],
    prefs: {},
    trail: ['v1'],
    created_at: '2026-12-16T10:00:00Z',
  }
  const ask = {
    piece: 't',
    axis: 'visual',
    prompt: 'More visual?',
    options: [
      { label: 'Text', value: false },
      { label: 'Visual', value: true },
    ],
    answered: false,
  }
  const view = {
    id: 'v1',
    session_id: 'sess-1',
    parent_id: null,
    edge: 'start',
    title: 'Neuroscience',
    icon: 'brain',
    region: 'brain',
    summary: '',
    source: 'root = Page([t])\nt = Text("One.")',
    sources: [],
    related: [],
    ghosts: [],
    known: false,
    position: null,
    ask: null,
  }
  let seen = null
  let store
  const transport = {
    async profile() {
      return { prefs: {}, has_prefs: true }
    },
    async sessions() {
      return []
    },
    async session() {
      return { session: baseSession, views: [view] }
    },
    async start(params, onEvent) {
      onEvent('session', { type: 'session', session: baseSession })
      onEvent('plan', {
        type: 'plan',
        view: { id: 'v1', title: 'Neuroscience', icon: 'brain', region: 'brain', parent_id: null, edge: 'start', provisional: false },
      })
      onEvent('token', { type: 'token', text: view.source })
      onEvent('meta', { type: 'meta', related: [], ghosts: [], summary: '', ask })
      seen = store.currentAsk
      onEvent('done', { type: 'done', view: { ...view, ask } })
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
  store = createExploreStore(transport, { slowMs: 0, errorMs: 0 })
  await store.startTopic('neuroscience')

  assert.deepEqual(seen, ask)
  assert.deepEqual(store.currentAsk, ask)
})
