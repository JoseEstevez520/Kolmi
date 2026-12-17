import test from 'node:test'
import assert from 'node:assert/strict'
import { runOne } from '../lib/runner.mjs'
import { scriptedClient } from './helpers.mjs'

const validOpenUI = `root = Lesson("Why we test", [intro, why])
intro = Scene("Before shipping, we check that the code does what we expect.", [Heading("Why we test")])
why = Scene("A test fails early, when fixing it is cheap. It also documents the expected behaviour.", [Bullets(["Fails early", "Documents behaviour"]), Callout("tip", "Write the test first.")])`

const invalidOpenUI = `root = Lesson("Why we test", [intro])
intro = Scene("Before shipping, we check that the code does what we expect.", [Heading("Why we test")])
unused = Scene("This one is dropped", [Heading("Dropped")])`

test('retry loop retries once and succeeds, recording each attempt', async () => {
  const client = scriptedClient([invalidOpenUI, validOpenUI])
  const run = await runOne({
    arm: 'a', subject: 'general', client, lesson: 'l', source: 'material',
    workDir: '/tmp/bench', dryRun: false, maxRetries: 2, systemTokens: 1200,
  })
  assert.equal(run.ok, true)
  assert.equal(run.attempts_count, 2)
  assert.equal(run.attempts[0].valid, false)
  assert.equal(run.attempts[1].valid, true)
  assert.equal(run.attempts[0].usage.prompt_tokens, 3000)
  assert.equal(run.system_share, 1200 / 3000)
})

test('retry loop gives up after maxRetries', async () => {
  const client = scriptedClient([invalidOpenUI, invalidOpenUI, invalidOpenUI])
  const run = await runOne({
    arm: 'a', subject: 'general', client, lesson: 'l', source: 'material',
    workDir: '/tmp/bench', dryRun: false, maxRetries: 2, systemTokens: 1200,
  })
  assert.equal(run.ok, false)
  assert.equal(run.attempts_count, 3)
})

test('retry loop stops at the first valid output', async () => {
  const client = scriptedClient([validOpenUI, validOpenUI, validOpenUI])
  const run = await runOne({
    arm: 'a', subject: 'general', client, lesson: 'l', source: 'material',
    workDir: '/tmp/bench', dryRun: false, maxRetries: 2, systemTokens: 1200,
  })
  assert.equal(run.ok, true)
  assert.equal(run.attempts_count, 1)
})
