import assert from 'node:assert/strict'
import { test } from 'node:test'
import {
  assignSolution,
  blocksSolution,
  fillGaps,
  gapsSolution,
  orderSolution,
  quizSolution,
  relateSolution,
  sortSolution,
} from '../src/components/routes/solutions.js'

test('solutions reuse the expected answers the exercises check against', () => {
  assert.deepEqual(quizSolution({ options: [{ text: 'a', ok: false }, { text: 'b', ok: true }] }).lines, ['b'])
  assert.deepEqual(
    sortSolution({ choices: [{ id: 'x', label: 'X' }], items: [{ text: 'one', answer: 'x' }] }).lines,
    ['one — X'],
  )
  assert.deepEqual(relateSolution({ pairs: [{ term: 'A', desc: 'a' }] }).lines, ['A — a'])
  assert.deepEqual(orderSolution({ steps: [{ text: 'first' }, { text: 'second' }] }).lines, ['1. first', '2. second'])
  assert.deepEqual(blocksSolution({ answer: ['throw', 'new'] }).lines, ['throw new'])
  assert.deepEqual(assignSolution({ params: [{ label: '`id`', answer: '42' }] }).lines, ['`id` — `42`'])
})

test('a gaps solution fills every gap with its first accepted answer', () => {
  const data = {
    code: 'String libro(@[[m1]] int [[n1]])',
    gaps: { m1: { accept: ['PathVariable', 'Path'] }, n1: { accept: ['numero'] } },
  }
  assert.equal(fillGaps(data.code, data.gaps), 'String libro(@PathVariable int numero)')
  assert.equal(gapsSolution(data)[0].code, 'String libro(@PathVariable int numero)')
})
