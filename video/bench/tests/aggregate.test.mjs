import test from 'node:test'
import assert from 'node:assert/strict'
import { mean, std, round } from '../lib/aggregate.mjs'
import { tokenCost, runCost } from '../lib/price.mjs'

test('mean and sample std', () => {
  assert.equal(mean([2, 4, 6]), 4)
  assert.equal(std([2, 4, 6]), 2)
  assert.equal(mean([]), null)
  assert.equal(std([5]), null)
  assert.equal(round(1.23456, 2), 1.23)
})

test('tokenCost splits cached and non-cached input', () => {
  const prices = { models: { m: { input: 1.0, output: 2.0, cached_input: 0.1 } } }
  const cost = tokenCost(prices, 'm', { prompt_tokens: 1000, completion_tokens: 500, cached_tokens: 400 })
  const expected = (600 / 1e6) * 1 + (400 / 1e6) * 0.1 + (500 / 1e6) * 2
  assert.ok(Math.abs(cost - expected) < 1e-12)
})

test('tokenCost returns null for an unverified (null) price', () => {
  const prices = { models: { m: { input: null, output: null } } }
  assert.equal(tokenCost(prices, 'm', { prompt_tokens: 1, completion_tokens: 1 }), null)
  assert.equal(tokenCost(prices, 'unknown', { prompt_tokens: 1, completion_tokens: 1 }), null)
})

test('runCost sums every attempt and is null when any attempt is unpriced', () => {
  const prices = { models: { m: { input: 1, output: 1 } } }
  const run = {
    attempts: [
      { usage: { prompt_tokens: 1000, completion_tokens: 100 } },
      { usage: { prompt_tokens: 2000, completion_tokens: 200 } },
    ],
  }
  assert.equal(runCost(prices, 'm', run), (3000 / 1e6) * 1 + (300 / 1e6) * 1)
})
