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
    const subject = piece.domains?.[0] ?? 'general'
    const result = validatePlan(piece.example, subject)
    assert.equal(result.ok, true, JSON.stringify(result.errors))
  })
}
