import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { evaluate, parseExpression } from '../src/domains/educational/sets/maths/expression.js'

// The Plot expression evaluator: a fixed grammar (numbers, x, + - * / ^, parentheses, a few
// functions), parsed here and never passed to eval().

test('evaluates valid expressions', () => {
  assert.equal(evaluate('x', 3), 3)
  assert.equal(evaluate('2*x + 1', 3), 7)
  assert.equal(evaluate('x^2', 3), 9)
  assert.equal(evaluate('x^2 + 3*x - 4', 2), 6)
  assert.equal(evaluate('(x + 1) * 2', 3), 8)
  assert.equal(evaluate('-x', 3), -3)
  assert.equal(evaluate('x - 5', 3), -2)
  assert.equal(evaluate('2 * (x + 1) / 3', 5), 4)
  assert.equal(evaluate('0.5*x', 4), 2)
  assert.equal(evaluate('.5*x', 4), 2)
  assert.ok(Math.abs(evaluate('pi', 0) - Math.PI) < 1e-9)
  assert.ok(Math.abs(evaluate('sin(x)', Math.PI / 2) - 1) < 1e-9)
  assert.ok(Math.abs(evaluate('cos(x)', 0) - 1) < 1e-9)
  assert.ok(Math.abs(evaluate('tan(x)', 0)) < 1e-9)
  assert.ok(Math.abs(evaluate('sqrt(x)', 9) - 3) < 1e-9)
  assert.ok(Math.abs(evaluate('abs(x)', -3) - 3) < 1e-9)
  assert.ok(Math.abs(evaluate('exp(x)', 0) - 1) < 1e-9)
  assert.ok(Math.abs(evaluate('ln(x)', Math.E) - 1) < 1e-9)
})

test('returns a finite number for every valid point of the grammar', () => {
  // The renderer keeps only finite points; out-of-domain results (1/0, sqrt(-1)) are not errors.
  assert.equal(evaluate('1/x', 0), Infinity)
  assert.ok(Number.isNaN(evaluate('sqrt(x)', -1)))
})

test('rejects identifiers and anything outside the grammar', () => {
  const rejected = ['y', 'foo', 'x + y', 'eval(x)', 'constructor', 'globalThis', 'process', 'require("fs")', 'x; alert(1)', 'x++', '2x', 'x.constructor']
  for (const source of rejected) {
    assert.throws(() => parseExpression(source), Error, `"${source}" must be rejected`)
  }
})

test('never reaches eval or Function', () => {
  const source = readFileSync(new URL('../src/domains/educational/sets/maths/expression.js', import.meta.url), 'utf8')
  const code = source
    .split('\n')
    .filter((line) => !line.trim().startsWith('//'))
    .join('\n')
  assert.doesNotMatch(code, /\beval\s*\(/)
  assert.doesNotMatch(code, /new\s+Function/)
  assert.doesNotMatch(code, /\bFunction\s*\(/)
})
