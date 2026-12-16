import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  clearRouteContext,
  markExerciseAssisted,
  usedAssistant,
  setRouteContext,
} from '../src/lib/routeContext.js'

test('revealing a solution marks the exercise as helped, like asking the assistant', () => {
  clearRouteContext()
  setRouteContext({ route_id: 1, page_id: 2, exercise: { id: 'ex-1', status: 'open' } })
  assert.equal(usedAssistant('ex-1'), false)
  markExerciseAssisted('ex-1')
  assert.equal(usedAssistant('ex-1'), true)
  assert.equal(usedAssistant('ex-2'), false)
  clearRouteContext()
  assert.equal(usedAssistant('ex-1'), false)
})
