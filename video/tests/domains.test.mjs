import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, readdirSync, statSync } from 'node:fs'
import { join } from 'node:path'
import { z } from 'zod'
import { registerDomain, unregisterDomain } from '../src/domains/index.js'
import { buildLibrary, promptOptions, subjects } from '../src/catalog/index.js'
import { validatePlan } from '../src/validate.js'

// Adding a domain must not touch the engine. This registers a throwaway one at runtime and checks
// that the subject, prompt and validator pick it up; and the engine's own sources must not name any
// domain (lessons, courses, teaching) or the app that uses the package.

const toy = {
  name: 'toy',
  summary: 'a throwaway domain',
  preamble: 'You write a toy video as OpenUI Lang.',
  rules: ['Toys only.'],
  example: 'root = Video("T", [s])\ns = Screen("Toy", [b])\nb = Beat("A toy.")',
  sets: {
    blocks: {
      name: 'blocks',
      summary: 'stacked blocks',
      example: 'root = Video("T", [s])\ns = Screen("Toy", [b])\nst = Stack(["a", "b", "c"])\nb = Beat("Three blocks.", [st])',
      parts: {
        Stack: {
          description: 'A stack of up to 3 labelled blocks.',
          props: () => z.object({ items: z.array(z.string().max(5)) }),
          layout: () => ({ prims: [], height: 0 }),
          check: (props, where, add) => {
            if ((props.items ?? []).length > 3) add(where, 'Stack: at most 3 blocks')
          },
        },
      },
    },
  },
}

test('a registered domain is a subject, has a prompt, validates and has a layout', () => {
  registerDomain(toy)
  try {
    assert.ok(subjects().includes('toy/blocks'))
    assert.ok(buildLibrary({}, 'toy/blocks').toSpec())
    assert.match(promptOptions('toy/blocks').preamble, /toy video/)
    assert.deepEqual(promptOptions('toy').additionalRules[0], 'Toys only.')
    assert.equal(validatePlan(toy.sets.blocks.example, 'toy/blocks').ok, true)
    const bad = validatePlan('root = Video("T", [s])\ns = Screen("Toy", [b])\nst = Stack(["a","b","c","d"])\nb = Beat("x.", [st])', 'toy/blocks')
    assert.ok(bad.errors.some((e) => e.message.includes('at most 3 blocks')))
  } finally {
    unregisterDomain('toy')
  }
  assert.ok(!subjects().includes('toy/blocks'))
})

function files(dir) {
  return readdirSync(dir).flatMap((f) => {
    const p = join(dir, f)
    return statSync(p).isDirectory() ? (f === 'domains' ? [] : files(p)) : [p]
  })
}

test('the engine names no domain and no app', () => {
  const src = new URL('../src', import.meta.url).pathname
  const words = /lesson|course|teach|student|learner|kolmi|educat/i
  const hits = files(src).filter((f) => /\.(js|vue|css)$/.test(f)).flatMap((f) =>
    readFileSync(f, 'utf8').split('\n').map((line, i) => [f, i + 1, line]).filter(([, , line]) => words.test(line)).map(([f2, n, l]) => `${f2.replace(src, 'src')}:${n}: ${l.trim()}`))
  assert.deepEqual(hits, [])
})
