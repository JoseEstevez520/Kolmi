import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { createParser } from '@openuidev/lang-core'
import { buildLibrary } from '../src/catalog/index.js'
import { toVideo } from '../src/engine/model.js'
import { COLUMN, layoutVideo, soundEvents } from '../src/engine/layout.js'

// The layout is the engine's contract with the model: no coordinates in the plan, stable keys between
// beats, marks that land on elements, and a frame everything fits in.

const source = readFileSync(new URL('../examples/dom-leer/dom-leer.oui', import.meta.url), 'utf8')
const parse = (src, subject = 'general') => toVideo(createParser(buildLibrary({}, subject).toJSONSchema(), 'Video').parse(src).root)
const beats = layoutVideo(parse(source))
const at = (i, k) => beats[i].prims.find((p) => p.k === k)

test('the reference lesson lays out in 22 beats with nothing out of the frame', () => {
  assert.equal(beats.length, 22)
  assert.deepEqual(beats.flatMap((b) => b.problems), [])
  for (const b of beats) assert.ok(b.bottom <= COLUMN.bottom, `beat bottom ${b.bottom}`)
})

test('the tree is laid out as the reference draws it: leaves spaced 260 apart, parents centred', () => {
  const tree = (id) => at(1, `tree.${id}`)
  const centre = (p) => p.x + p.w / 2
  assert.deepEqual([centre(tree('a')), centre(tree('b')), centre(tree('c'))], [1215, 1475, 1735])
  assert.equal(centre(tree('ul')), 1475)
  assert.equal(centre(tree('s')), 1475, 'the span hangs under its li')
})

test('a piece keeps its key and its place from one beat to the next', () => {
  for (const k of ['page', 'page.a', 'tree.ul', 'tree.s']) {
    const a = at(1, k), b = at(5, k)
    assert.ok(a && b, `${k} exists in both beats`)
    assert.deepEqual([a.x, a.y, a.w, a.h], [b.x, b.y, b.w, b.h])
  }
  // and a different statement name is a different piece: the console that appears later is new
  assert.equal(at(6, 'outNull.0'), undefined)
  assert.ok(beats[7].prims.some((p) => p.k.startsWith('outNull')))
})

test('marks light the element they name, in every piece that carries it', () => {
  const b = beats[4] // querySelectorAll lights li.plato twice, in the window and in the tree
  const lit = b.prims.filter((p) => /\bsolid\b/.test(p.c)).map((p) => p.e).sort()
  assert.deepEqual(lit, ['page.a', 'page.b', 'tree.a', 'tree.b'])
  assert.ok(!b.prims.find((p) => p.l && /solid/.test(p.c)), 'lines are never lit')
})

test('a mark on nothing, a piece too tall and a wide row are reported with the beat', () => {
  const bad = parse('root = Video("t", [s])\ns = Screen("T", [b])\nr = Cells(["a"])\nb = Beat("x.", [r], [], {"r.9": "solid"})')
  assert.match(layoutVideo(bad)[0].problems[0], /matches no element/)
  const tall = parse(`root = Video("t", [s])\ns = Screen("T", [b], k)\nk = Code(["x"])\nb1 = Browser("a", [["a","x"],["b","x"],["c","x"],["d","x"],["e","x"]])\nt = Tree([["a","a"],["b","b","a"],["c","c","b"],["d","d","c"]])\nb = Beat("x.", [b1, t])`)
  assert.match(layoutVideo(tall)[0].problems.join(' '), /need \d+px of the \d+px/)
  const wide = parse('root = Video("t", [s])\ns = Screen("T", [b])\nc = Cells(["aaaaaaaaaaaa","b","c","d","e","f","g","h"])\nb = Beat("x.", [c])')
  assert.match(layoutVideo(wide)[0].problems.join(' '), /wide/)
})

test('light sounds follow what changes: a swap at a new code screen, ticks, an ok that closes a screen', () => {
  const s = soundEvents(beats)
  assert.equal(s[0], null)
  assert.equal(s[2], 'swap')
  assert.equal(s[3], 'tick')
  assert.equal(s[7], 'ok')
  assert.equal(s.filter((x) => x === 'swap').length, 4)
})

test('a screen without code centres its pieces instead of leaving the left half empty', () => {
  const v = parse('root = Video("t", [s])\ns = Screen("T", [b])\nl = List([["a", "x"]])\nb = Beat("x.", [l])')
  const [beat] = layoutVideo(v)
  const item = beat.prims.find((p) => p.k === 'l.a')
  assert.ok(Math.abs(item.x + (item.w * item.s) / 2 - 960) < 1, 'the item is centred on the frame')
  assert.equal(item.s, 1.3, 'a lone piece is scaled up to fill the room')
})

test('without code the engine composes by the pieces a screen shows, once per screen', () => {
  const one = layoutVideo(parse('root = Video("t", [s])\ns = Screen("T", [a])\nt = Table("x", [["a", "b"]])\na = Beat("x.", [t])'))[0]
  const cell = one.prims.find((p) => p.k === 't.a')
  assert.ok(cell.x >= 340 && cell.s === 1.3, 'one piece takes the wide centred region, scaled up')
  const two = layoutVideo(parse('root = Video("t", [s])\ns = Screen("T", [a, b])\nl = List([["a", "x"]])\nt = Table("x", [["a", "b"]])\na = Beat("x.", [l])\nb = Beat("y.", [l, t])'))
  const first = two[0].prims.find((p) => p.k === 'l.a')
  const later = two[1].prims.find((p) => p.k === 'l.a')
  assert.deepEqual([first.x, first.y], [later.x, later.y], 'a piece does not move when another appears')
  assert.ok(two[1].prims.find((p) => p.k === 't.a').x > later.x + later.w - 1, 'the second piece takes the other column')
})

test('a piece that replaces one of the same kind is the same piece changing: cells keep their identity', () => {
  const v = parse('root = Video("t", [s])\ns = Screen("T", [a, b, c], k)\nk = Code(["x"])\nx1 = Cells(["5", "2", "9"])\nx2 = Cells(["2", "5", "9"])\nx3 = Cells(["2", "5", "7", "9"])\na = Beat("x.", [x1], 0)\nb = Beat("y.", [x2], 0)\nc = Beat("z.", [x3], 0, {"x3.2": "solid"})')
  const [a, b, c] = layoutVideo(v)
  const at = (beat, k) => beat.prims.find((p) => p.k === k)
  assert.ok(at(a, 'x1#5') && at(b, 'x1#5'), 'the 5 is the same element after the swap')
  assert.ok(at(a, 'x1#5').x < at(b, 'x1#5').x, 'and it moved to the right')
  assert.ok(at(c, 'x1#7') && !at(b, 'x1#7'), 'an inserted value is a new element')
  assert.ok(at(c, 'x1#7').c.includes('solid'), 'a mark uses the name the plan gave the piece and a position')
  assert.equal(at(c, 'x1#7').e, 'x3.2')
})

test('focus: when a beat lights something in a piece, the rest of that piece dims; nothing else does', () => {
  const lit = beats[2] // getElementById lights tree.ul
  const dims = (b, prefix) => b.prims.filter((p) => p.e?.startsWith(prefix + '.') && /\bdim\b/.test(p.c)).map((p) => p.e)
  assert.deepEqual(dims(lit, 'tree').sort(), ['tree.a', 'tree.b', 'tree.c', 'tree.s'])
  assert.deepEqual(dims(lit, 'page'), [], 'a piece with nothing lit stays in full view')
  assert.ok(!lit.prims.find((p) => p.k === 'page' && /dim/.test(p.c)), 'the window frame never dims')
  assert.deepEqual(dims(beats[0], 'page'), [], 'with nothing lit, everything is in full view')
  assert.ok(!lit.prims.some((p) => p.l && /dim/.test(p.c)), 'lines do not dim')
})

test('focus is not a sound event', () => {
  const a = { screen: 0, prims: [{ k: 'x', e: 'p.a', t: '1', c: 'box' }] }
  const b = { screen: 0, prims: [{ k: 'x', e: 'p.a', t: '1', c: 'box dim' }] }
  assert.equal(soundEvents([a, b])[1], null)
})
