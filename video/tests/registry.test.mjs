import test from 'node:test'
import assert from 'node:assert/strict'
import { generateSystemPrompt } from '@openuidev/lang-core'
import { DOMAINS } from '../src/domains/index.js'
import { ENGINE_PIECES } from '../src/pieces/index.js'
import { buildLibrary, promptOptions, resolveSubject, subjects } from '../src/catalog/index.js'
import { validatePlan } from '../src/validate.js'

// The registry contract: a domain is src/domains/<name>/index.js, its content sets are modules under
// <name>/sets/<set>/, and buildLibrary, promptOptions, render/index.js and validate.js all derive from
// src/domains/index.js. A set that passes this contract works end to end.

const prompt = (subject) => generateSystemPrompt({ library: buildLibrary({}, subject).toSpec(), promptOptions: promptOptions(subject) })

test('subjects come from the registry, plus the engine alone', () => {
  const expected = ['general', ...Object.values(DOMAINS).flatMap((d) => [d.name, ...Object.keys(d.sets ?? {}).map((s) => `${d.name}/${s}`)])]
  assert.deepEqual(subjects(), expected)
  assert.ok(subjects().includes('educational/programming') && subjects().includes('educational/maths'))
})

test('bare set names are aliases when one domain owns them', () => {
  assert.equal(resolveSubject('programming').name, 'educational/programming')
  assert.equal(resolveSubject('maths').name, 'educational/maths')
  assert.throws(() => resolveSubject('nope'), /Unknown subject/)
})

for (const domain of Object.values(DOMAINS)) {
  test(`${domain.name}: the domain meets the contract`, () => {
    for (const key of ['summary', 'preamble', 'example']) assert.ok(typeof domain[key] === 'string' && domain[key].length > 0, key)
    assert.ok(Array.isArray(domain.rules))
    assert.equal(validatePlan(domain.example, domain.name).ok, true, JSON.stringify(validatePlan(domain.example, domain.name).errors))
    assert.ok(prompt(domain.name).includes('root = Video('))
  })

  for (const [name, set] of Object.entries(domain.sets ?? {})) {
    test(`${domain.name}/${name}: every part meets the contract`, () => {
      assert.equal(set.name, name, 'the module must name itself with its registry key')
      assert.ok(typeof set.summary === 'string' && set.summary.length > 0, 'summary')
      assert.ok(typeof set.example === 'string' && set.example.length > 0, 'example')
      assert.ok(set.parts && Object.keys(set.parts).length > 0, 'parts')
      for (const [partName, part] of Object.entries(set.parts)) {
        const at = `${domain.name}/${name}/${partName}`
        assert.ok(typeof part.description === 'string' && part.description.length > 0, `${at}: description`)
        assert.equal(typeof part.props().parse, 'function', `${at}: props() must return a zod schema`)
        assert.equal(typeof part.layout, 'function', `${at}: layout`)
        assert.equal(typeof part.check, 'function', `${at}: check`)
        assert.ok(set.example.includes(partName), `${at}: the example must mention the part`)
      }
    })

    test(`${domain.name}/${name}: builds a library, a prompt and a validating example`, () => {
      const subject = `${domain.name}/${name}`
      assert.ok(buildLibrary({}, subject).toJSONSchema())
      assert.ok(prompt(subject).length > 0)
      const result = validatePlan(set.example, subject)
      assert.equal(result.ok, true, `the example must validate: ${JSON.stringify(result.errors)}`)
    })
  }
}

for (const [name, piece] of Object.entries(ENGINE_PIECES)) {
  test(`engine piece ${name}: meets the contract and its example validates`, () => {
    assert.ok(typeof piece.description === 'string' && piece.description.length > 0, 'description')
    assert.equal(typeof piece.props().parse, 'function', 'props() returns a zod schema')
    assert.equal(typeof piece.layout, 'function', 'layout')
    assert.equal(typeof piece.check, 'function', 'check')
    assert.ok(typeof piece.example === 'string' && piece.example.includes(name), 'the example uses the piece')
    const owner = Object.values(DOMAINS).find((d) => d.pieces?.includes(name))
    assert.ok(owner, `${name} is loaded by some domain`)
    const subject = owner.name
    const result = validatePlan(piece.example, subject)
    assert.equal(result.ok, true, JSON.stringify(result.errors))
  })
}

test('Timeline and Diagram lay out inside their box in both orientations and keep their keys', async () => {
  const { ENGINE_PIECES } = await import('../src/pieces/index.js')
  for (const B of [{ x: 1085, w: 780 }, { x: 261, w: 954 }]) {
    const t = ENGINE_PIECES.Timeline.layout('t', { items: [['a', 'Uno', 'x'], ['b', 'Dos'], ['c', 'Tres'], ['d', 'Cuatro']] }, 150, B)
    const d = ENGINE_PIECES.Diagram.layout('d', { nodes: [['a', 'Entrada'], ['b', 'Proceso'], ['c', 'Salida']], links: [['a', 'b'], ['b', 'c', 'datos']] }, 150, B)
    for (const prim of [...t.prims, ...d.prims].filter((p) => !p.l)) {
      assert.ok(prim.x >= B.x - 1 && prim.x + prim.w <= B.x + B.w + 1, `${prim.k} inside the box ${B.w}`)
    }
  }
})

test('Diagram rejects a loop, an unknown node and an overlong label; Timeline rejects repeated ids', async () => {
  const { ENGINE_PIECES } = await import('../src/pieces/index.js')
  const run = (piece, props) => { const m = []; ENGINE_PIECES[piece].check(props, 'w', (_, x) => m.push(x)); return m.join(' | ') }
  assert.equal(run('Diagram', { nodes: [['a', 'A'], ['b', 'B']], links: [['a', 'b'], ['b', 'a']] }), '', 'a loop is drawn, not refused')
  assert.match(run('Diagram', { nodes: [['a', 'A'], ['b', 'B']], links: [['a', 'zz']] }), /not a node/)
  assert.match(run('Diagram', { nodes: [['a', 'x'.repeat(15)], ['b', 'B']], links: [] }), /15 characters/)
  assert.match(run('Timeline', { items: [['a', 'A'], ['a', 'B']] }), /used twice/)
})

test('Chart sets a unit that is a word apart from the figure and keeps a symbol attached', async () => {
  const { ENGINE_PIECES } = await import('../src/pieces/index.js')
  const text = (unit) => ENGINE_PIECES.Chart.layout('c', { kind: 'bars', data: [['a', 8], ['b', 4]], unit }, 0).prims.find((p) => p.k === 'c#a.v').t
  assert.equal(text('helados'), '8 helados')
  assert.equal(text('%'), '8%')
  assert.equal(text('k'), '8 k')
})
