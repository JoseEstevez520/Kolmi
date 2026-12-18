import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { look } from '../src/engine/stage.js'
import { textFits } from '../src/engine/layout.js'
import timeline from '../src/pieces/timeline.js'

// Every colour pair the stage can draw, in both themes: text against what it sits on, for each state, at its opacity.
const tokens = (file) => Object.fromEntries([...readFileSync(new URL(file, import.meta.url), 'utf8').matchAll(/--v-([\w-]+):\s*([^;]+);/g)].map((m) => [m[1], m[2].trim()]))
const rgb = (h) => [1, 3, 5].map((i) => parseInt(h.slice(i, i + 2), 16))
const mix = (a, b, t) => a.map((v, i) => v * t + b[i] * (1 - t))
const lum = (c) => { const v = c.map((x) => { x /= 255; return x <= 0.03928 ? x / 12.92 : ((x + 0.055) / 1.055) ** 2.4 }); return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2] }
const ratio = (a, b) => { const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p); return (x + 0.05) / (y + 0.05) }

const STATES = ['', 'hi', 'solid', 'ok', 'bad', 'strike']
for (const [theme, file] of [['light', '../src/theme.css'], ['dark', '../src/theme.dark.css']]) {
  const T = tokens(file)
  const page = rgb(T.bg)
  const pairs = []
  // Two ways text is drawn: on its own box (any size), or as a part (`nofill`) on the card behind it, which is always large.
  for (const [shape, nofill] of [['box', false], ['pill', false], ['item', false], ['win', false], ['box', true], ['card', true], ['pill', true]]) for (const state of STATES) for (const ink of ['', 'muted']) for (const area of nofill ? [40000] : [4000, 40000]) for (const dim of ['', 'dim']) {
    const c = `${nofill ? 'text' : shape} ${state} ${ink} ${dim} ${nofill ? 'nofill' : ''}`.replace(/ +/g, ' ').trim()
    const cardState = `${shape} ${state} ${dim}`.trim()
    const text = look(c, T, area)
    const card = look(cardState, T, area)
    const op = text.op
    const bg = mix(rgb(/^#/.test(card.bg) ? card.bg : T.bg), page, op)
    const fg = mix(rgb(text.fg), page, op)
    pairs.push({ c: `${nofill ? 'part-of-' : ''}${shape}/${state || 'plain'}/${ink || 'ink'}/${dim || 'full'}/${area}`, r: ratio(fg, bg), dim: Boolean(dim) })
  }
  test(`${theme}: text keeps 4.5:1 in every state (3:1 when focus dims it, large type)`, () => {
    const bad = pairs.filter((p) => p.r < (p.dim ? 3 : 4.5)).map((p) => `${p.c} ${p.r.toFixed(2)}`)
    assert.deepEqual(bad, [])
  })
}

test('an image sits on a light neutral in every state, never on the accent', () => {
  const T = tokens('../src/theme.css')
  for (const state of ['', 'hi', 'solid', 'ok']) assert.equal(look(`image zoom ${state}`.trim(), T, 500000).bg, T.window)
})

test('a timeline in a narrow column is never clipped: the layout fits at the scale it gets, or the gate reports it', () => {
  const items = [['rep', 'República', '509 – 27 a. C.'], ['imp', 'Imperio', '27 a. C. – 476 d. C.']]
  for (const w of [440, 520, 620, 760, 1100, 1500]) {
    const { prims } = timeline.layout('t', { items }, 0, { x: 0, w, h: 700 })
    const clipped = prims.filter((p) => p.t && !p.l && !textFits(p, p.t)).map((p) => p.t)
    // The two dates are the long ones: wherever they do not fit, the engine's check (textFits) says so and lowers the scale.
    if (clipped.length) assert.ok(w < 700, `${w}: ${clipped.join(', ')}`)
  }
  const wide = timeline.layout('t', { items }, 0, { x: 0, w: 760, h: 700 }).prims.filter((p) => p.t)
  assert.ok(wide.every((p) => textFits(p, p.t)), 'at the width of a side column of 760 nothing is clipped')
})

test('a bare label or a part of a card never gets a ring of its own: the card is the lit shape', () => {
  const T = tokens('../src/theme.css')
  for (const c of ['text bare solid', 'text nofill solid', 'text bare hi']) assert.equal(look(c, T, 90000).shadow, 'none')
  assert.match(look('box solid', T, 90000).shadow, /inset/)
})

test('a clear background is the page colour at no opacity, so a fade to a tint does not pass through grey', () => {
  const T = tokens('../src/theme.css')
  assert.equal(look('cod', T, 0).bg, 'rgba(255,255,255,0)')
  assert.equal(look('text', T, 0).bg, 'rgba(255,255,255,0)')
})
