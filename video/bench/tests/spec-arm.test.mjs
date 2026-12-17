import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { validateSpec } from '../lib/spec-validate.mjs'

const example = '```js\n' + readFileSync(new URL('../prompts/js-study-videos/06-dom-cambiar.mjs', import.meta.url), 'utf8') + '\n```'

test('the series\' own example passes the spec gate', () => {
  const r = validateSpec(example)
  assert.deepEqual(r.errors, [])
  assert.ok(r.beats > 15)
})

test('the gate names a box outside the frame, a repeated key and a lit line that does not exist', () => {
  const bad = '```js\nimport { box } from "./lib.mjs";\nexport default { title: "t", beats: [\n{ say: "a.", code: ["x"], hl: [3], v: [box("k", 1800, 100, 300, 90, "1"), box("k", 10, 10, 50, 50, "2")] },\n{ say: "b." }, { say: "c." }] };\n```'
  const msgs = validateSpec(bad).errors.map((e) => e.message).join(' | ')
  assert.match(msgs, /leaves the frame/)
  assert.match(msgs, /used twice/)
  assert.match(msgs, /not a line of the code/)
})

test('a script that throws is reported', () => {
  assert.match(validateSpec('```js\nexport default { beats: nope }\n```').errors[0].message, /does not run/)
})
