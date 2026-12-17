import test from 'node:test'
import assert from 'node:assert/strict'
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'
import { withBackoff } from '../lib/client.mjs'

const RUN = fileURLToPath(new URL('../run.mjs', import.meta.url))
const quiet = { sleep: async () => {}, log: () => {} }

test('a 502 is waited out and retried, with a growing wait', async () => {
  const waits = []
  let calls = 0
  const result = await withBackoff(
    async () => {
      if (++calls < 4) throw Object.assign(new Error('engine unavailable'), { status: 502 })
      return 'ok'
    },
    { sleep: async (ms) => waits.push(ms), log: () => {} },
  )
  assert.equal(result, 'ok')
  assert.deepEqual(waits, [3000, 6000, 12000])
})

test('429 and 504 are retried; a 400 is a bug and surfaces at once', async () => {
  for (const status of [429, 504]) {
    let calls = 0
    assert.equal(await withBackoff(async () => (++calls < 2 ? Promise.reject(Object.assign(new Error('x'), { status })) : 'ok'), quiet), 'ok')
  }
  let calls = 0
  await assert.rejects(withBackoff(async () => { calls++; throw Object.assign(new Error('bad request'), { status: 400 }) }, quiet), /bad request/)
  assert.equal(calls, 1)
})

test('a provider that never recovers gives up after the tries', async () => {
  let calls = 0
  await assert.rejects(withBackoff(async () => { calls++; throw Object.assign(new Error('down'), { status: 503 }) }, { ...quiet, tries: 3 }), /down/)
  assert.equal(calls, 3)
})

test('--resume keeps finished runs and only makes the missing ones', () => {
  const dir = mkdtempSync(join(tmpdir(), 'bench-resume-'))
  const first = spawnSync('node', [RUN, '--dry-run', '--arms', 'a', '--lessons', 'programming-map', '--reps', '1', '--out', dir], { encoding: 'utf8' })
  assert.equal(first.status, 0, first.stderr)
  const file = /results written to (.+)/.exec(first.stdout)[1].trim()
  const before = readFileSync(file, 'utf8').split('\n').filter(Boolean).length
  const again = spawnSync('node', [RUN, '--dry-run', '--arms', 'a', '--lessons', 'programming-map', '--reps', '2', '--resume', file], { encoding: 'utf8' })
  assert.equal(again.status, 0, again.stderr)
  assert.match(again.stdout, /a programming-map rep 1: already in the file, skipped/)
  assert.match(again.stdout, /a programming-map rep 2: ok=true/)
  const lines = readFileSync(file, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l))
  assert.equal(lines.length, before + 1, 'only the second repetition was added')
  assert.equal(lines.filter((l) => l.kind === 'meta').length, 1, 'no second meta line')
  assert.equal(lines.filter((l) => l.kind === 'calibration').length, 1, 'calibration is not repeated')
})
