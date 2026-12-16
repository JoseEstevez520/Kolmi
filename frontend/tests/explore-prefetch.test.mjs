import assert from 'node:assert/strict'
import test from 'node:test'
import {
  createPrefetchScheduler,
  isIntentEvent,
  normalizeTitle,
  prefetchTargetKey,
} from '../src/lib/explore-prefetch.js'
import { createExploreStore } from '../src/lib/explore.js'

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms))
const TARGET = {
  sessionId: 'sess-1',
  fromViewId: 'v1',
  gesture: 'beside',
  title: 'Glia',
}

test('intent prefetch waits 500 ms, then sends once per target', async () => {
  const sent = []
  const scheduler = createPrefetchScheduler({ send: (target) => sent.push(target), delay: 20 })
  scheduler.schedule(TARGET)
  await sleep(5)
  assert.equal(sent.length, 0)
  await sleep(30)
  assert.deepEqual(sent, [TARGET])
  scheduler.schedule(TARGET)
  await sleep(30)
  assert.equal(sent.length, 1)
  assert.equal(scheduler.hasSent(TARGET), true)
})

test('leaving before the delay cancels the prefetch, and re-entering can send it later', async () => {
  const sent = []
  const scheduler = createPrefetchScheduler({ send: (target) => sent.push(target), delay: 25 })
  scheduler.schedule(TARGET)
  await sleep(8)
  scheduler.cancel()
  await sleep(35)
  assert.equal(sent.length, 0)
  assert.equal(scheduler.hasSent(TARGET), false)

  scheduler.schedule(TARGET)
  await sleep(35)
  assert.deepEqual(sent, [TARGET])
})

test('moving to another target cancels the first pending prefetch', async () => {
  const sent = []
  const scheduler = createPrefetchScheduler({ send: (target) => sent.push(target), delay: 20 })
  const other = {
    sessionId: 'sess-1',
    fromViewId: 'v1',
    gesture: 'ghost',
    title: 'Dopamine',
  }
  scheduler.schedule(TARGET)
  await sleep(6)
  scheduler.schedule(other)
  await sleep(35)
  assert.deepEqual(sent, [other])
  assert.equal(scheduler.hasSent(TARGET), false)
})

test('touch and non-keyboard focus never count as intent', () => {
  assert.equal(isIntentEvent({ type: 'pointerenter', pointerType: 'touch' }), false)
  assert.equal(isIntentEvent({ type: 'pointerenter', pointerType: 'mouse' }), true)
  const notFocusVisible = {
    type: 'focus',
    target: { matches: (selector) => (selector === ':focus-visible' ? false : true) },
  }
  const focusVisible = {
    type: 'focus',
    target: { matches: (selector) => (selector === ':focus-visible' ? true : false) },
  }
  assert.equal(isIntentEvent(notFocusVisible), false)
  assert.equal(isIntentEvent(focusVisible), true)
})

test('target keys normalize titles and the store sends a silent best-effort prefetch', async () => {
  assert.equal(normalizeTitle('  Glia   cells '), 'glia cells')
  assert.notEqual(
    prefetchTargetKey({ ...TARGET, title: 'Glia' }),
    prefetchTargetKey({ ...TARGET, title: 'Glia cells' }),
  )
  const calls = []
  const transport = {
    async prefetch(params) {
      calls.push(params)
      return { ok: true, key: 'k' }
    },
  }
  const store = createExploreStore(transport, { slowMs: 0, errorMs: 0 })
  store.state.session = { id: 'sess-1', trail: [] }
  store.state.viewId = 'v1'
  const answer = await store.prefetch({
    gesture: 'beside',
    piece: { kind: 'related', ref: 'Glia', text: 'Glia' },
  })
  assert.deepEqual(answer, { ok: true, key: 'k' })
  assert.deepEqual(calls, [
    {
      session_id: 'sess-1',
      from_view_id: 'v1',
      gesture: 'beside',
      piece: { kind: 'related', ref: 'Glia', text: 'Glia' },
    },
  ])
  // A failing prefetch is swallowed: nothing changes on screen.
  const broken = createExploreStore(
    {
      async prefetch() {
        throw new Error('offline')
      },
    },
    { slowMs: 0, errorMs: 0 },
  )
  broken.state.session = { id: 'sess-1', trail: [] }
  broken.state.viewId = 'v1'
  assert.equal(await broken.prefetch({ gesture: 'beside' }), null)
})
