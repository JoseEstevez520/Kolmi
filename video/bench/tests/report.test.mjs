import test from 'node:test'
import assert from 'node:assert/strict'
import { report } from '../report.mjs'

function makeRun(arm, lesson, subject, ok, attempts, seconds) {
  return {
    kind: 'run', arm, lesson, subject, model: 'fake-model', dry_run: true, rep: 1, ok,
    attempts_count: attempts, system_tokens: 1200, system_share: 0.4,
    attempts: Array.from({ length: attempts }, (_, i) => ({
      n: i + 1,
      usage: { prompt_tokens: 3000, completion_tokens: 400, total_tokens: 3400 },
      latency_ms: 1,
      valid: ok || i < attempts - 1,
      errors: [],
      output_chars: 500,
      seconds,
    })),
  }
}

test('report prints the table, ratios, and n/a for unpriced models', () => {
  const runs = [
    makeRun('a', 'programming-map', 'programming', true, 1, 40),
    makeRun('a', 'programming-map', 'programming', true, 1, 42),
    makeRun('b', 'programming-map', 'programming', true, 2, 41),
    makeRun('c', 'programming-map', 'programming', true, 1, 40),
  ]
  const out = report(runs)
  assert.match(out, /vs \(a\) tok/)
  assert.match(out, /vs \(a\) \$/)
  assert.match(out, /success/)
  assert.match(out, /Generative-video models/)
  assert.match(out, /Veo 3/)
  // fake-model has no price entry -> money prints n/a, never a guess
  assert.match(out, /n\/a/)
  // the asymmetry note must be stated
  assert.match(out, /Asymmetry/)
})

test('report states the ratio against arm (a)', () => {
  const runs = [
    makeRun('a', 'l', 'general', true, 1, 30),
    makeRun('a', 'l', 'general', true, 1, 30),
    makeRun('b', 'l', 'general', true, 1, 30),
  ]
  const out = report(runs)
  assert.match(out, /1\.00×/)
})

test('report handles a lesson with zero arm (a) runs (no crash, ratio n/a)', () => {
  const runs = [makeRun('b', 'l', 'general', true, 1, 30)]
  const out = report(runs)
  assert.match(out, /n\/a/)
})
