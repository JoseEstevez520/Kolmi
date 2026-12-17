import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { validatePlan } from '../src/validate.js'

// Negative fixtures: each is a plan the validator must reject. They are the proof that the
// checks fail when they should, not only pass on valid plans (the same idea as chalkreel's
// examples/bad-*.txt). Each fixture names the problem it triggers.

const fixture = (name) => readFileSync(fileURLToPath(new URL(`./fixtures/${name}`, import.meta.url)), 'utf8')

const cases = [
  { file: 'bad-symbols.lang', subject: 'general', where: 'Scene 1', message: 'The narration has symbols that cannot be read aloud (markup, code, links); say it in words' },
  { file: 'bad-array-mark.lang', subject: 'programming', where: 'Scene 1, part 1 (Array)', message: 'Array: mark 5 is not a cell index (0 to 1)' },
  { file: 'bad-plot-expr.lang', subject: 'maths', where: 'Scene 1, part 1 (Plot)', message: 'Plot: "y" is not allowed: use x, numbers, + - * / ^, parentheses, sin, cos, tan, sqrt, abs, exp, ln, pi' },
  { file: 'bad-double-wrap.lang', subject: 'general', where: 'Scene /parts/0', message: 'field "/parts/0" expects Heading | Bullets | Callout | Code | Table but got array' },
  { file: 'bad-invented-part.lang', subject: 'general', where: 'Foo', message: 'Unknown component "Foo" — not found in catalog or builtins. Available components: Lesson, Scene, Heading, Bullets, Callout, Code, Table' },
  { file: 'bad-code-width.lang', subject: 'general', where: 'Scene 1, part 1 (Code)', message: 'Code: a line is 47 characters; at most 46' },
]

for (const c of cases) {
  test(`fixture ${c.file} fails as it should`, () => {
    const result = validatePlan(fixture(c.file), c.subject)
    assert.equal(result.ok, false, `${c.file} must be rejected`)
    assert.ok(
      result.errors.some((e) => e.where === c.where && e.message === c.message),
      `expected "${c.message}" at "${c.where}", got ${JSON.stringify(result.errors)}`,
    )
  })
}
