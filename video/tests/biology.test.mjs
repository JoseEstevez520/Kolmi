import test from 'node:test'
import assert from 'node:assert/strict'
import bio from '../src/domains/educational/sets/biology/index.js'
import { cells } from '../src/domains/educational/sets/biology/cell.js'
import { layoutVideo, overlaps } from '../src/engine/layout.js'
import { setAssets } from '../src/engine/assets.js'
import { validatePlan } from '../src/validate.js'

const plan = (piece, id, state) => `root = Video("Plants",[s])
s = Screen("Plants",[b])
p = ${piece}
b = Beat("Look here.",[p],0,${JSON.stringify(id ? { ['p.' + id]: state } : {})})`
const errors = (piece, ctx) => validatePlan(plan(piece), 'biology', ctx).errors.map(e => e.message).join(' ')

for (const [kind, id] of Object.entries({ Cell: 'wall', Process: 'light', Versus: 'fuel', Species: 'head' })) {
  test(`${kind}: all marks reach the named element`, () => {
    for (const state of ['hi', 'solid', 'ok', 'bad', 'off', 'strike', 'hide']) {
      const result = validatePlan(plan(bio.parts[kind].example, id, state), 'biology')
      assert.equal(result.ok, true, JSON.stringify(result.errors))
    }
  })
}

test('Biology limits explain how to repair a plan', () => {
  assert.match(errors('Cell("animal",[["wall","Wall"]])'), /membrane.*cytoplasm.*nucleus.*lysosome/)
  assert.match(errors('Cell("plant",[["wall","A very long label"]])'), /keep it to 16/)
  assert.match(errors('Process([["a","One"]])'), /2 to 6/)
  assert.match(errors('Process([["a","One"],["a","Two"]])'), /used twice/)
  assert.match(errors('Process([["a","One","","invalid"],["b","Two"]])'), /not an icon/)
  assert.match(errors('Versus("A","B",[["a","x","y","z"],["b","x","y","An excessively long value"]])'), /keep it to 20/)
  assert.match(errors('Species("file:1","Oak","Quercus",[["a","Tree"]])'), /2 to 4/)
  assert.match(errors(bio.parts.Species.example, { images: ['file:2'] }), /images you were given.*file:2/)
})

const cases = [
  ...Object.keys(cells).map(kind => ['Cell', { kind, parts: Object.keys(cells[kind]).map(id => [id, id]) }]),
  ['Process', { steps: [['a', 'Light', 'Capture', 'zap'], ['b', 'Sugar']], inputs: ['Water', 'Light'], outputs: ['Sugar'] }],
  ['Process', { steps: Array.from('abcdef', id => [id, 'Phase', 'Detail', 'layers']) }],
  ['Versus', { leftTitle: 'Animal', rightTitle: 'Plant', rows: Array.from('abcdef', id => [id, 'Wall', 'No', 'Yes']) }],
  ['Species', { image: 'file:1', name: 'Sunflower', latin: 'Helianthus annuus', facts: Array.from('abcd', id => [id, 'Broad leaves', 'layers']) }],
]
for (const scale of [1, 1.3, 1.6]) {
  test(`Biology at ${scale}×: unique keys, readable type and no collisions`, () => {
    for (const [kind, props] of cases) {
      const w = ['Cell', 'Species'].includes(kind) ? 1720 : 1240
      const { prims } = bio.parts[kind].layout('p', props, 0, { x: 0, w: w / scale, h: 735 / scale })
      assert.equal(new Set(prims.map(p => p.k)).size, prims.length)
      for (const p of prims) {
        if (p.t && p.e !== null) assert.doesNotMatch(p.c, /fine/)
        p.s = scale
        p.x *= scale
        p.y *= scale
      }
      assert.deepEqual(overlaps(prims), [], kind)
    }
  })
}

test('Cell keeps the nucleus while adding parts and focuses its label and leader together', () => {
  const beats = ['first', 'next'].map((name, i) => ({
    show: [{ name, kind: 'Cell', props: { kind: 'animal', parts: [['nucleus', 'Nucleus'], ['golgi', 'Golgi']].slice(0, i + 1) } }],
    mark: i ? { 'next.nucleus': 'solid' } : {},
  }))
  const [a, b] = layoutVideo({ screens: [{ beats }] }, { Cell: bio.parts.Cell.layout })
  assert.match(a.prims[0].k, /membrane/)
  const group = b.prims.filter(p => p.e === 'next.nucleus')
  assert.equal(group.length, 3)
  for (const p of group) {
    assert.match(p.c, /solid/)
    assert.ok(a.prims.some(q => q.k === p.k))
  }
  assert.match(b.prims.find(p => p.e === 'next.golgi').c, /dim/)
})

test('Species keeps the supplied portrait aspect and credit', () => {
  setAssets({ pic: { src: 'portrait.jpg', width: 400, height: 600, credit: 'Author' } })
  try {
    const { prims } = bio.parts.Species.layout('p', { image: 'pic', name: 'Oak' }, 0)
    assert.equal(prims[0].w / prims[0].h, 2 / 3)
    assert.match(prims[0].html, /portrait.jpg/)
    assert.equal(prims[1].t, 'Author')
  } finally { setAssets({}) }
})

test('Process connects cards horizontally in a wide frame and vertically beside another piece', () => {
  const props = { steps: [['a', 'Capture light'], ['b', 'Build sugar']] }
  for (const w of [1240, 620]) {
    const { prims } = bio.parts.Process.layout('p', props, 0, { x: 0, w, h: 735 })
    const [a, b] = prims.filter(p => p.c.includes('card'))
    assert.equal(a.y === b.y, w === 1240)
    assert.equal(a.x === b.x, w === 620)
    assert.equal(prims.filter(p => p.l).length, 3)
  }
})
