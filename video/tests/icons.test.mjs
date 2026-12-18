import test from 'node:test'
import assert from 'node:assert/strict'
import { validatePlan } from '../src/validate.js'
import { ICON_NAMES, iconSvg, checkIcon } from '../src/engine/icons.js'

const plan = (piece) => `root = Video("t", [s])\ns = Screen("T", [b])\np = ${piece}\nb = Beat("A sentence.", [p])`

test('every allowed icon has drawable SVG, and nothing else does', () => {
  assert.ok(ICON_NAMES.length >= 50)
  for (const name of ICON_NAMES) assert.match(iconSvg(name), /<svg[^>]*><(path|circle|rect|line|polyline|polygon|ellipse)/, name)
  assert.equal(iconSvg('crown'), '')
  assert.equal(iconSvg(undefined), '')
})

test('an unknown icon is an error that names valid ones; an allowed one validates', () => {
  const bad = validatePlan(plan('List([["a", "One", "crown"], ["b", "Two"]])'), 'educational')
  assert.ok(bad.errors.some((e) => e.message.includes('"crown" is not an icon') && e.message.includes('Use one of')), JSON.stringify(bad.errors))
  assert.equal(validatePlan(plan('List([["a", "One", "book"], ["b", "Two", "clock"]])'), 'educational').ok, true)
  assert.equal(validatePlan(plan('Timeline([["a", "Start", "1900", "calendar"], ["b", "End", "", "flag"]])'), 'educational').ok, false)
  assert.equal(validatePlan(plan('Timeline([["a", "Start", "1900", "calendar"], ["b", "End", "2000", "clock"]])'), 'educational').ok, true)
  assert.equal(validatePlan(plan('Diagram([["a", "Client", "user"], ["b", "Server", "server"]], [["a", "b"]])'), 'educational').ok, true)
  const msgs = []
  checkIcon('cod', 'w', (w, m) => msgs.push(m), 'List')
  assert.ok(msgs[0].includes('code'))
})
