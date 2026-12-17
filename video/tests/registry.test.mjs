import test from 'node:test'
import assert from 'node:assert/strict'
import { generateSystemPrompt } from '@openuidev/lang-core'
import { SETS, SET_NAMES } from '../src/sets/index.js'
import { SUBJECTS, buildLibrary, promptOptions } from '../src/catalog/index.js'
import { validatePlan } from '../src/validate.js'

// The registry contract: one set = one module under src/sets/<name>/, listed in src/sets/index.js.
// buildLibrary, promptOptions, render/index.js and validate.js all derive from that registry, so
// a set that passes this contract works end to end (subject, prompt, renderer, checks, example).

const stub = { render: () => null }

test('the registry is the single list of subjects', () => {
  assert.deepEqual(SET_NAMES, Object.keys(SETS))
  assert.deepEqual(SUBJECTS, ['general', ...SET_NAMES])
  assert.ok(SET_NAMES.length >= 2, 'expect at least the programming and maths sets')
})

for (const [name, set] of Object.entries(SETS)) {
  test(`${name}: every part meets the contract`, () => {
    assert.equal(set.name, name, 'the module must name itself with its registry key')
    assert.ok(typeof set.summary === 'string' && set.summary.length > 0, 'summary')
    assert.ok(typeof set.example === 'string' && set.example.length > 0, 'example')
    assert.ok(set.parts && typeof set.parts === 'object' && Object.keys(set.parts).length > 0, 'parts')

    for (const [partName, part] of Object.entries(set.parts)) {
      const at = `${name}/${partName}`
      assert.ok(typeof part.description === 'string' && part.description.length > 0, `${at}: description`)
      assert.equal(typeof part.props, 'function', `${at}: props must be a function`)
      const schema = part.props()
      assert.equal(typeof schema.parse, 'function', `${at}: props() must return a zod schema`)
      assert.equal(typeof part.render, 'function', `${at}: render must be a function`)
      assert.equal(typeof part.check, 'function', `${at}: check must be a function`)
      assert.ok(set.example.includes(partName), `${at}: the example must mention the part`)
    }
  })

  test(`${name}: builds a library, a prompt, and a validating example`, () => {
    const library = buildLibrary(new Proxy({}, { get: () => stub }), name)
    assert.ok(library.toJSONSchema(), 'builds a JSON schema')
    assert.ok(library.toSpec(), 'builds a prompt spec')

    const prompt = generateSystemPrompt({ library: library.toSpec(), promptOptions: promptOptions(name) })
    assert.ok(typeof prompt === 'string' && prompt.length > 0, 'generateSystemPrompt works')

    const result = validatePlan(set.example, name)
    assert.equal(result.ok, true, `the example must validate: ${JSON.stringify(result.errors)}`)
  })
}
