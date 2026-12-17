import test from 'node:test'
import assert from 'node:assert/strict'
import { validatePlan } from '../src/validate.js'

const plan = (checks) => `root = Video("t", [s], ${checks})\ns = Screen("T", [b])\nb = Beat("x.")`
const msgs = (r) => r.errors.map((e) => e.message).join(' | ')

test('a check that runs the real code and agrees passes', () => {
  assert.deepEqual(validatePlan(plan('[["[1,2,3].map(x => x * 2)", "[2,4,6]"], ["Number(\\"4\\") + 1", "5"]]'), 'programming').errors, [])
})

test('a check that disagrees with the video names the expression, what it gives and what the video says', () => {
  assert.match(msgs(validatePlan(plan('[["[1,2,3].map(x => x * 2)", "[2,6]"]]'), 'programming')), /Check: \[1,2,3\]\.map\(x => x \* 2\) gives \[2,4,6\], the video says \[2,6\]/)
})

test('a throwing snippet, an endless loop and a reach for the host are all caught', () => {
  assert.match(msgs(validatePlan(plan('[["nope()", "1"]]'), 'programming')), /throws/)
  assert.match(msgs(validatePlan(plan('[["(() => { while (true) {} })()", "1"]]'), 'programming')), /throws \(.*(timed out|Script execution)/i)
  const r = validatePlan(plan('[["typeof process + typeof require", "\\"undefinedundefined\\""]]'), 'programming')
  assert.deepEqual(r.errors, [], 'process and require do not exist in the sandbox')
})

test('checks outside the programming subject, and expected values that are not JSON, are explained', () => {
  assert.equal(validatePlan(plan('[["1+1", "2"]]'), 'general').ok, false, 'the general catalogue has no checks to give')
  assert.match(msgs(validatePlan(plan('[["1+1", "dos"]]'), 'programming')), /not JSON/)
})
