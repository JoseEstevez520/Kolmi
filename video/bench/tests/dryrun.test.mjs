import test from 'node:test'
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { mkdtempSync, readFileSync, readdirSync, rmSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { resolve, dirname } from 'node:path'
import { fileURLToPath } from 'node:url'

const HERE = dirname(fileURLToPath(import.meta.url))
const BENCH = resolve(HERE, '..')

test('--dry-run runs the full pipeline and writes a labelled JSONL', () => {
  const out = mkdtempSync(resolve(tmpdir(), 'bench-'))
  const r = spawnSync('node', [resolve(BENCH, 'run.mjs'), '--dry-run', '--arms', 'a,b', '--lessons', 'programming-map', '--reps', '2', '--out', out], { encoding: 'utf8' })
  assert.equal(r.status, 0, r.stderr || r.stdout)

  const file = readdirSync(out).find((f) => f.endsWith('.jsonl'))
  assert.ok(file, 'no jsonl written')
  const lines = readFileSync(resolve(out, file), 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l))

  const meta = lines.find((l) => l.kind === 'meta')
  assert.ok(meta)
  assert.equal(meta.dry_run, true)
  assert.equal(meta.model, 'fake-model')

  const runs = lines.filter((l) => l.kind === 'run')
  // 2 arms × 1 lesson × 2 reps
  assert.equal(runs.length, 4)
  for (const run of runs) {
    assert.equal(run.dry_run, true)
    assert.equal(run.ok, true)
    assert.equal(run.attempts_count, 1)
    assert.ok(run.attempts[0].usage.prompt_tokens > 0)
  }

  // the report can be generated from it
  const rep = spawnSync('node', [resolve(BENCH, 'report.mjs'), resolve(out, file)], { encoding: 'utf8' })
  assert.equal(rep.status, 0, rep.stderr)
  assert.match(rep.stdout, /dry-run/)

  rmSync(out, { recursive: true, force: true })
})
