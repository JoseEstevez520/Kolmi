import test from 'node:test'
import assert from 'node:assert/strict'
import { validate, extractOpenUI } from '../lib/arms.mjs'
import { jsonToOpenUI, jsonSchema, exampleJson } from '../lib/json-plan.mjs'
import { promptOptions } from '../lib/openui.mjs'

const good = `root = Video("Why we test", [s])
s = Screen("Why we test", [a, b])
why = List([["early", "Fails early"], ["docs", "Documents behaviour"]])
a = Beat("Why do we write tests? We want to know the code does what we expect.", [why])
b = Beat("A test fails early, when fixing it is cheap.", [why], [], {"why.early": "solid"})`
const orphaned = good + '\nunused = Note("x")'

test('arm (a) accepts a valid plan and reports beats/seconds', () => {
  const v = validate('a', good, { subject: 'general' })
  assert.equal(v.ok, true)
  assert.equal(v.scenes, 2)
  assert.ok(v.seconds > 0)
})

test('arm (a) rejects an orphaned variable', () => {
  const v = validate('a', orphaned, { subject: 'general' })
  assert.equal(v.ok, false)
  assert.ok(v.errors.some((e) => /unused/.test(e.message)), JSON.stringify(v.errors))
})

test('arm (b): the JSON derived from each subject\'s example passes', () => {
  for (const subject of ['general', 'educational', 'programming', 'maths']) {
    const v = validate('b', JSON.stringify(exampleJson(subject)), { subject })
    assert.equal(v.ok, true, `${subject}: ${JSON.stringify(v.errors)}`)
  }
})

test('arm (b) rejects missing screens and an unknown piece type', () => {
  assert.equal(validate('b', JSON.stringify({ title: 'x' }), { subject: 'general' }).ok, false)
  const bad = { title: 'T', pieces: { x: { type: 'Nope' } }, screens: [{ title: 's', beats: [{ say: 'a.', show: ['x'] }] }] }
  const v = validate('b', JSON.stringify(bad), { subject: 'general' })
  assert.equal(v.ok, false)
  assert.match(v.errors[0].message, /unknown type/)
})

test('arm (b) equals arm (a): the JSON example converts to a plan with the same beats and seconds', () => {
  const source = promptOptions('educational').examples[0]
  const a = validate('a', source, { subject: 'educational' })
  const b = validate('a', jsonToOpenUI(exampleJson('educational'), 'educational'), { subject: 'educational' })
  assert.equal(b.ok, true)
  assert.equal(b.scenes, a.scenes)
  assert.equal(b.seconds, a.seconds)
})

test('jsonSchema is derived from the same catalogue (subject pieces present)', () => {
  const programming = jsonSchema('programming')
  assert.ok(programming.$defs.Transform && programming.$defs.Cells && programming.$defs.Tree)
  assert.ok(!programming.$defs.Plot)
  assert.ok(jsonSchema('maths').$defs.Plot)
  assert.ok(!jsonSchema('general').$defs.Transform)
})

test('extractOpenUI drops a fence and prose before root', () => {
  assert.ok(extractOpenUI('Here:\n```\n' + good + '\n```').startsWith('root = Video'))
})
