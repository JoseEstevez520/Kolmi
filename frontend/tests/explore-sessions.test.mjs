import assert from 'node:assert/strict'
import test from 'node:test'
import { ref } from 'vue'
import { createExploreStore } from '../src/lib/explore.js'

const SESSION_A = {
  id: 'sess-a',
  topic: 'Neuroscience',
  regions: [],
  prefs: {},
  trail: ['view-1'],
  created_at: '2026-12-16T09:00:00Z',
}
const SESSION_B = {
  id: 'sess-b',
  topic: 'Memory',
  regions: [],
  prefs: {},
  trail: ['view-2'],
  created_at: '2026-12-15T09:00:00Z',
}
const VIEW_1 = {
  id: 'view-1',
  session_id: 'sess-a',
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
}
const VIEW_2 = {
  ...VIEW_1,
  id: 'view-2',
  session_id: 'sess-b',
  title: 'Memory',
  source: 'root = Page([t])\nt = Text("Two.")',
}

function makeTransport() {
  const calls = { sessions: 0, session: [], remove: [] }
  let list = [
    { id: SESSION_B.id, topic: SESSION_B.topic, created_at: SESSION_B.created_at, views: 1 },
    { id: SESSION_A.id, topic: SESSION_A.topic, created_at: SESSION_A.created_at, views: 1 },
  ]
  return {
    calls,
    async profile() {
      return { prefs: {}, has_prefs: true }
    },
    async sessions() {
      calls.sessions += 1
      return list.map((one) => ({ ...one }))
    },
    async session(id) {
      calls.session.push(id)
      if (String(id) === SESSION_B.id) return { session: SESSION_B, views: [VIEW_2] }
      return { session: SESSION_A, views: [VIEW_1] }
    },
    async start(params, onEvent) {
      onEvent('session', {
        type: 'session',
        session: { ...SESSION_A, id: 'sess-new', topic: params.topic },
      })
      onEvent('plan', {
        type: 'plan',
        view: { id: 'view-new', title: params.topic, icon: 'brain', region: 'brain', parent_id: null, edge: 'start', provisional: false },
      })
      onEvent('token', { type: 'token', text: VIEW_1.source })
      onEvent('done', { type: 'done', view: { ...VIEW_1, id: 'view-new', session_id: 'sess-new' } })
      list = [
        { id: 'sess-new', topic: params.topic, created_at: '2026-12-16T12:00:00Z', views: 1 },
        ...list,
      ]
    },
    async step() {},
    async prefs(prefs) {
      return { prefs }
    },
    async known({ view_id, known }) {
      return { view: { id: view_id, known } }
    },
    async remove(id) {
      calls.remove.push(id)
      list = list.filter((one) => String(one.id) !== String(id))
      return { ok: true }
    },
  }
}

test('past sessions load newest first and refresh when a topic starts', async () => {
  const transport = makeTransport()
  const store = createExploreStore(transport, { slowMs: 0, errorMs: 0 })
  await store.loadSessions()
  assert.deepEqual(
    store.state.sessions.map((one) => one.id),
    [SESSION_A.id, SESSION_B.id],
  )

  const before = transport.calls.sessions
  await store.startTopic('Synapses')
  assert.equal(store.state.session.id, 'sess-new')
  assert.equal(transport.calls.sessions, before + 1)
  assert.equal(store.state.sessions[0].id, 'sess-new')
  assert.equal(store.state.sessions[0].topic, 'Synapses')
})

test('deleting the open session resets Explore and drops it from the list', async () => {
  const transport = makeTransport()
  const store = createExploreStore(transport, { slowMs: 0, errorMs: 0 })
  await store.loadSessions()
  await store.loadSession(SESSION_A.id)
  assert.equal(store.state.session.id, SESSION_A.id)
  assert.equal(store.state.viewId, VIEW_1.id)

  await store.deleteSession(SESSION_A.id)
  assert.deepEqual(transport.calls.remove, [SESSION_A.id])
  assert.equal(store.state.session, null)
  assert.equal(store.state.viewId, null)
  assert.deepEqual(
    store.state.sessions.map((one) => one.id),
    [SESSION_B.id],
  )
})

test('opening a session loads the last trail view and is instant from cache afterwards', async () => {
  const transport = makeTransport()
  const store = createExploreStore(transport, { slowMs: 0, errorMs: 0 })

  await store.loadSession(SESSION_A.id)
  assert.deepEqual(transport.calls.session, [SESSION_A.id])
  assert.equal(store.state.viewId, VIEW_1.id)
  assert.equal(store.state.session.topic, 'Neuroscience')

  await store.loadSession(SESSION_B.id)
  assert.deepEqual(transport.calls.session, [SESSION_A.id, SESSION_B.id])
  assert.equal(store.state.viewId, VIEW_2.id)

  await store.loadSession(SESSION_A.id)
  assert.deepEqual(transport.calls.session, [SESSION_A.id, SESSION_B.id])
  assert.equal(store.state.session.id, SESSION_A.id)
  assert.equal(store.state.viewId, VIEW_1.id)
})

test('a late aborted stream does not overwrite a newly loaded cached session', async () => {
  const transport = makeTransport()
  const store = createExploreStore(transport, { slowMs: 0, errorMs: 0 })
  await store.loadSession(SESSION_A.id)
  await store.loadSession(SESSION_B.id)
  await store.loadSession(SESSION_A.id)

  let release
  const stuck = new Promise((resolve) => (release = resolve))
  let signal = null
  transport.step = async (params, onEvent, runSignal) => {
    signal = runSignal
    onEvent('plan', {
      type: 'plan',
      view: { id: 'view-a-new', title: 'Pending', icon: '', region: '', parent_id: 'view-1', edge: 'deeper', provisional: true },
    })
    await stuck
  }

  const pending = store.step({ gesture: 'deeper' })
  assert.equal(store.state.streaming, true)
  assert.equal(store.state.viewId, 'view-a-new')

  await store.loadSession(SESSION_B.id)
  assert.equal(signal.aborted, true)
  assert.equal(store.state.session.id, SESSION_B.id)
  assert.equal(store.state.viewId, VIEW_2.id)

  release()
  await pending
  assert.equal(store.state.session.id, SESSION_B.id)
  assert.equal(store.state.viewId, VIEW_2.id)
  assert.equal(store.state.streaming, false)
  assert.deepEqual(store.state.session.trail, ['view-2'])
  assert.equal(store.state.views['view-a-new'], undefined)
})

test('out-of-order session responses keep only the latest request', async () => {
  const pending = {}
  const signals = {}
  const transport = {
    async profile() {
      return { prefs: {}, has_prefs: true }
    },
    async sessions() {
      return []
    },
    async session(id, signal) {
      signals[id] = signal
      return new Promise((resolve) => (pending[id] = resolve))
    },
  }
  const store = createExploreStore(transport, { slowMs: 0, errorMs: 0 })

  const loadingA = store.loadSession(SESSION_A.id)
  const loadingB = store.loadSession(SESSION_B.id)
  assert.equal(signals[SESSION_A.id].aborted, true)

  pending[SESSION_B.id]({ session: SESSION_B, views: [VIEW_2] })
  await loadingB
  assert.equal(store.state.session.id, SESSION_B.id)
  assert.equal(store.state.viewId, VIEW_2.id)
  assert.equal(store.state.loading, false)

  pending[SESSION_A.id]({ session: SESSION_A, views: [VIEW_1] })
  await loadingA
  assert.equal(store.state.session.id, SESSION_B.id)
  assert.equal(store.state.viewId, VIEW_2.id)
  assert.equal(store.state.loading, false)
})

test('an account change clears prefs, profile state, sessions and the session cache', async () => {
  const userId = ref('user-a')
  const calls = { profile: 0, session: [] }
  const transport = {
    async profile() {
      calls.profile += 1
      return { prefs: { depth: 'deep' }, has_prefs: true }
    },
    async sessions() {
      return [{ id: SESSION_A.id, topic: SESSION_A.topic, created_at: SESSION_A.created_at, views: 1 }]
    },
    async session(id) {
      calls.session.push(id)
      return { session: { ...SESSION_A, prefs: { depth: 'deep' } }, views: [VIEW_1] }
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
  const store = createExploreStore(transport, { slowMs: 0, errorMs: 0, userId })

  await store.loadProfile()
  await store.loadSessions()
  await store.loadSession(SESSION_A.id)
  await store.loadSession(SESSION_A.id)
  assert.equal(calls.profile, 1)
  assert.deepEqual(calls.session, [SESSION_A.id])
  assert.equal(store.state.profileLoaded, true)
  assert.equal(store.state.prefs.depth, 'deep')
  assert.equal(store.state.hasPrefs, true)
  assert.equal(store.state.sessionsLoaded, true)

  userId.value = null
  assert.equal(store.state.session, null)
  assert.equal(store.state.viewId, null)
  assert.deepEqual(store.state.views, {})
  assert.deepEqual(store.state.prefs, {})
  assert.equal(store.state.hasPrefs, false)
  assert.equal(store.state.profileLoaded, false)
  assert.deepEqual(store.state.sessions, [])
  assert.equal(store.state.sessionsLoaded, false)
  assert.equal(store.state.loading, false)
  assert.equal(store.state.streaming, false)

  userId.value = 'user-b'
  await store.loadProfile()
  assert.equal(calls.profile, 2)
  await store.loadSession(SESSION_A.id)
  assert.deepEqual(calls.session, [SESSION_A.id, SESSION_A.id])
  assert.equal(store.state.session.id, SESSION_A.id)
})

test('an account change aborts in-flight stream and session load requests', async () => {
  const userId = ref('user-a')
  let streamSignal = null
  let releaseStream
  let loadSignal = null
  let resolveLoad
  const transport = {
    async profile() {
      return { prefs: {}, has_prefs: true }
    },
    async sessions() {
      return []
    },
    session(id, signal) {
      loadSignal = signal
      return new Promise((resolve) => (resolveLoad = resolve))
    },
    async start(params, onEvent, signal) {
      streamSignal = signal
      onEvent('session', {
        type: 'session',
        session: { ...SESSION_A, id: 'sess-stream', trail: ['view-1'], prefs: { depth: 'deep' } },
      })
      onEvent('plan', {
        type: 'plan',
        view: { id: 'view-1', title: 'Pending', icon: '', region: '', parent_id: null, edge: 'start', provisional: true },
      })
      await new Promise((resolve) => (releaseStream = resolve))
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
  const store = createExploreStore(transport, { slowMs: 0, errorMs: 0, userId })

  const streaming = store.startTopic('Neuroscience')
  assert.equal(store.state.streaming, true)
  assert.equal(streamSignal.aborted, false)

  userId.value = null
  assert.equal(streamSignal.aborted, true)
  assert.equal(store.state.streaming, false)
  assert.equal(store.state.session, null)
  assert.deepEqual(store.state.prefs, {})
  releaseStream()
  await streaming
  assert.equal(store.state.session, null)

  userId.value = 'user-b'
  const loading = store.loadSession('sess-x')
  assert.equal(store.state.loading, true)
  assert.equal(loadSignal.aborted, false)

  userId.value = 'user-c'
  assert.equal(loadSignal.aborted, true)
  assert.equal(store.state.loading, false)
  resolveLoad({ session: SESSION_A, views: [VIEW_1] })
  await loading
  assert.equal(store.state.session, null)
  assert.equal(store.state.loading, false)
})
