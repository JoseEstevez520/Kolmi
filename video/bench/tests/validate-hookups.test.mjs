import test from 'node:test'
import assert from 'node:assert/strict'
import { validate } from '../lib/arms.mjs'
import { jsonToOpenUI, jsonSchema, JSON_EXAMPLES } from '../lib/json-plan.mjs'

const goodGeneral = `root = Lesson("Why we test", [intro, why])
intro = Scene("Before shipping, we check that the code does what we expect.", [Heading("Why we test")])
why = Scene("A test fails early, when fixing it is cheap. It also documents the expected behaviour.", [Bullets(["Fails early", "Documents behaviour"]), Callout("tip", "Write the test first.")])`

const orphaned = `root = Lesson("Why we test", [intro])
intro = Scene("Before shipping, we check that the code does what we expect.", [Heading("Why we test")])
unused = Scene("This one is dropped", [Heading("Dropped")])`

test('arm (a) accepts a valid plan and reports scenes/seconds', () => {
  const v = validate('a', goodGeneral, { subject: 'general' })
  assert.equal(v.ok, true)
  assert.equal(v.scenes, 2)
  assert.ok(v.seconds > 0)
})

test('arm (a) rejects an orphaned variable', () => {
  const v = validate('a', orphaned, { subject: 'general' })
  assert.equal(v.ok, false)
  assert.ok(v.errors.some((e) => /unused/.test(e.message)), JSON.stringify(v.errors))
})

test('arm (b) accepts the JSON example (programming)', () => {
  const v = validate('b', JSON.stringify(JSON_EXAMPLES.programming), { subject: 'programming' })
  assert.equal(v.ok, true)
  assert.equal(v.scenes, 2)
})

test('arm (b) rejects missing scenes', () => {
  const v = validate('b', JSON.stringify({ title: 'x' }), { subject: 'programming' })
  assert.equal(v.ok, false)
  assert.ok(v.errors.length > 0)
})

test('arm (b) rejects an unknown part type', () => {
  const bad = { title: 'T', scenes: [{ narration: 'n', parts: [{ type: 'Nope', x: 1 }] }] }
  const v = validate('b', JSON.stringify(bad), { subject: 'programming' })
  assert.equal(v.ok, false)
  assert.match(v.errors[0].message, /unknown part type/)
})

test('arm (b) equals arm (a): the JSON example converts to the same plan', () => {
  const a = validate('a', goodGeneral, { subject: 'general' })
  const source = jsonToOpenUI(JSON_EXAMPLES.general, 'general')
  const b = validate('a', source, { subject: 'general' })
  assert.equal(b.ok, true)
  assert.equal(b.scenes, a.scenes)
  assert.equal(b.seconds, a.seconds)
})

test('jsonSchema is derived from the same catalogue (subject parts present)', () => {
  const programming = jsonSchema('programming')
  assert.ok(programming.$defs.Transform)
  assert.ok(programming.$defs.Array)
  assert.ok(programming.$defs.Scene)
  assert.ok(!programming.$defs.Plot) // maths-only part
  const maths = jsonSchema('maths')
  assert.ok(maths.$defs.Plot)
  assert.ok(maths.$defs.Equation)
  const general = jsonSchema('general')
  assert.ok(!general.$defs.Transform && !general.$defs.Plot)
})
