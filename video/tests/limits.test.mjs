import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { validatePlan } from '../src/validate.js'

// Every message the validator gives a model, each triggered by a minimal plan. The messages are the
// product: a model that reads them can fix its plan on a retry.

const beat = (extra = '', say = 'Hola.') => `root = Video("T", [s])\ns = Screen("T", [b], c)\nc = Code(["a", "b"])\nr = Cells(["1", "2"])\nb = Beat(${JSON.stringify(say)}, [r], [0]${extra})`
const plan = (body) => `root = Video("T", [s])\ns = Screen("T", [b])\n${body}`
const cases = [
  { name: 'a clean plan', source: beat(), ok: true },
  { name: 'no narration', source: beat('', ' '), where: 'Screen 1, beat 1', message: 'It says nothing' },
  { name: 'too long a sentence', source: beat('', 'a'.repeat(161)), where: 'Screen 1, beat 1', message: 'It says 161 characters; at most 160' },
  { name: 'symbols that cannot be read', source: beat('', 'Use `x` here'), where: 'Screen 1, beat 1', message: 'cannot be read aloud' },
  { name: 'inline piece with no name', source: 'root = Video("T", [s])\ns = Screen("T", [b])\nb = Beat("x.", [Cells(["a"])])', where: 'Screen 1, beat 1', message: 'has no name' },
  { name: 'lit line that does not exist', source: beat().replace('[0]', '[7]'), where: 'Screen 1, beat 1', message: 'Line 7 does not exist' },
  { name: 'lit line without code', source: plan('r = Cells(["1"])\nb = Beat("x.", [r], [0])'), where: 'Screen 1, beat 1', message: 'has no Code' },
  { name: 'unknown state', source: beat(', {"r.0": "shiny"}'), where: 'Screen 1, beat 1', message: '"shiny" is not a state' },
  { name: 'mark without a piece', source: beat(', {"zero": "solid"}'), where: 'Screen 1, beat 1', message: 'write it as "piece.id"' },
  { name: 'mark that lands on nothing', source: beat(', {"r.9": "solid"}'), where: 'Beat 1', message: 'matches no element' },
  { name: 'too many cells', source: plan(`r = Cells(${JSON.stringify(Array(9).fill('a'))})\nb = Beat("x.", [r])`), where: 'Screen 1, beat 1, r (Cells)', message: '9 cells; at most 8' },
  { name: 'a long cell', source: plan('r = Cells(["abcdefghijklm"])\nb = Beat("x.", [r])'), where: 'Screen 1, beat 1, r (Cells)', message: 'a cell is 13 characters' },
  { name: 'a tree node with a missing parent', source: plan('t = Tree([["a","a"],["b","b","zz"]])\nb = Beat("x.", [t])'), where: 'Screen 1, beat 1, t (Tree)', message: 'parent "zz", which is not a node' },
  { name: 'a variable that is not a pair', source: plan('v = Vars([["x"]])\nb = Beat("x.", [v])'), where: 'Screen 1, beat 1, v (Vars)', message: 'every entry is a [name, value] pair' },
  { name: 'a long console line', source: plan(`o = Console(["${'x'.repeat(39)}"])\nb = Beat("x.", [o])`), where: 'Screen 1, beat 1, o (Console)', message: 'a line is 39 characters' },
  { name: 'code too wide', source: beat().replace('Code(["a", "b"])', `Code(["${'x'.repeat(51)}"])`), where: 'Screen 1', message: 'a line is 51 characters' },
  { name: 'code too tall', source: beat().replace('Code(["a", "b"])', `Code(${JSON.stringify(Array(11).fill('x'))})`), where: 'Screen 1', message: '11 lines; at most 10' },
  { name: 'an invented piece', source: plan('i = Image("x")\nb = Beat("x.", [i])'), where: 'Image', message: 'Unknown component "Image"' },
  { name: 'wrong root', source: 'root = Heading("x")', where: 'plan', message: 'The root must be root = Video' },
  { name: 'a piece nobody shows', source: beat() + '\nz = Note("unused")', where: 'plan', message: '"z" is defined but nothing uses it' },
]

for (const c of cases) {
  test(`validator: ${c.name}`, () => {
    const r = validatePlan(c.source, 'general')
    if (c.ok) return assert.deepEqual(r.errors, [])
    assert.equal(r.ok, false)
    assert.ok(r.errors.some((e) => e.where.includes(c.where) && e.message.includes(c.message)), `expected ${c.where}: ${c.message}; got ${JSON.stringify(r.errors)}`)
  })
}

test('the reference lesson is valid and says what its beats say', () => {
  const r = validatePlan(readFileSync(new URL('../examples/dom-leer/dom-leer.oui', import.meta.url), 'utf8'), 'general')
  assert.deepEqual(r.errors, [])
  assert.equal(r.beats, 22)
  assert.equal(r.says[0], 'El navegador convierte el HTML en un árbol de objetos.')
  assert.ok(r.seconds > 60 && r.seconds < 110)
})

test('subtitles are on in the educational domain and off for the engine alone', () => {
  const plan = 'root = Video("T", [s])\ns = Screen("T", [b])\nb = Beat("Hola.")'
  assert.equal(validatePlan(plan, 'general').subtitles, false)
  assert.equal(validatePlan(plan, 'educational').subtitles, true)
  assert.equal(validatePlan(plan, 'programming').subtitles, true)
})
