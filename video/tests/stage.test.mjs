import test from 'node:test'
import assert from 'node:assert/strict'
import { countUp } from '../src/engine/stage.js'

test('numbers count up to the new value and stop on it', () => {
  const steps = countUp('0', '12')
  assert.equal(steps.at(-1), '12')
  const values = steps.map(Number)
  assert.deepEqual(values, [...values].sort((x, y) => x - y), 'monotonic')
  assert.ok(steps.length >= 4 && steps.length <= 14)
})

test('a number inside a sentence counts and the rest stays', () => {
  const steps = countUp('Pulpo · 12', 'Pulpo · 15')
  assert.ok(steps.every((s) => s.startsWith('Pulpo · ')))
  assert.equal(steps.at(-1), 'Pulpo · 15')
})

test('decimals keep the target\'s precision and a falling number counts down', () => {
  assert.equal(countUp('1,5', '4,25').at(-1), '4,25')
  const down = countUp('9', '3').map(Number)
  assert.deepEqual(down, [...down].sort((x, y) => y - x))
})

test('texts that differ in words, markup or not at all are not counted', () => {
  assert.equal(countUp('null', '5'), null)
  assert.equal(countUp('a 1', 'b 2'), null)
  assert.equal(countUp('<span>1</span>', '<span>2</span>'), null)
  assert.equal(countUp('7', '7'), null)
})
