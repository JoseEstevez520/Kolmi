import assert from 'node:assert/strict'
import { test } from 'node:test'
import { continueRoute } from '../src/lib/routeProgress.js'

const route = (id, last_page_id, next_page_id, last_activity_at) => ({ id, last_page_id, next_page_id, last_activity_at })

test('continue picks the route worked on most recently, not the first in API order', () => {
  const routes = [
    route(1, 11, 12, '2026-01-02T10:00:00Z'),
    route(2, 21, 22, '2026-01-03T10:00:00Z'),
    route(3, 31, 32, '2026-01-01T10:00:00Z'),
  ]
  assert.equal(continueRoute(routes).id, 2)
})

test('continue skips finished or untouched routes', () => {
  const routes = [
    route(1, 11, 12, '2026-01-02T10:00:00Z'),
    route(2, 21, null, '2026-01-03T10:00:00Z'),
    route(3, null, 31, null),
  ]
  assert.equal(continueRoute(routes).id, 1)
  assert.equal(continueRoute([]), null)
})

test('solving an exercise counts as activity even before the page is done', () => {
  const routes = [
    route(1, 11, 12, '2026-01-02T10:00:00Z'),
    route(2, null, 21, '2026-01-03T10:00:00Z'),
  ]
  assert.equal(continueRoute(routes).id, 2)
})
