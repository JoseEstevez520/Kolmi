import assert from 'node:assert/strict'
import { test } from 'node:test'
import { firstMismatch, isAccepted, wrongSlots } from '../src/components/routes/checks.js'
import { gapRight, splitGaps } from '../src/components/routes/gaps.js'
import { lineSet, tokens } from '../src/components/routes/highlight.js'
import { parseMarks, plainText } from '../src/components/routes/marks.js'

test('marks: code, coloured words and plain text', () => {
  assert.deepEqual(parseMarks('Un **servidor|violet** usa `8080`.'), [
    { kind: 'text', value: 'Un ' },
    { kind: 'word', value: 'servidor', color: 'violet' },
    { kind: 'text', value: ' usa ' },
    { kind: 'code', value: '8080' },
    { kind: 'text', value: '.' },
  ])
  assert.equal(parseMarks('**negrita**')[0].color, undefined)
  assert.equal(plainText('Un **servidor|violet** usa `8080`.'), 'Un servidor usa 8080.')
  assert.deepEqual(parseMarks(undefined), [])
})

test('order: a slot is right when it holds the step that belongs there', () => {
  assert.deepEqual(wrongSlots([0, 1, 2]), [])
  assert.deepEqual(wrongSlots([1, 0, 2]), [0, 1])
  assert.deepEqual(wrongSlots([0, null, 2]), [1])
})

test('blocks: any accepted answer counts, and the first wrong piece is found', () => {
  const accepted = [['a', 'b', 'c'], ['a', 'c', 'b']]
  assert.equal(isAccepted(['a', 'c', 'b'], accepted), true)
  assert.equal(isAccepted(['a', 'b'], accepted), false)
  assert.equal(isAccepted(['a', 'b', 'x'], accepted), false)
  assert.equal(firstMismatch(['a', 'x', 'c'], ['a', 'b', 'c']), 1)
  assert.equal(firstMismatch(['a', 'b'], ['a', 'b', 'c']), 2)
})

test('gaps: spaces at the ends and doubled ones do not count, case does', () => {
  assert.equal(gapRight('  println ', ['println']), true)
  assert.equal(gapRight('Println', ['println']), false)
  assert.equal(gapRight('Hasta   luego', ['Hasta luego']), true)
  assert.equal(gapRight('', ['x']), false)
  assert.equal(gapRight(undefined, ['x']), false)
  assert.equal(gapRight('9090', /^\d{4}$/), true)
  assert.deepEqual(splitGaps('a [[x]] b [[y]]'), [{ text: 'a ' }, { gap: 'x' }, { text: ' b ' }, { gap: 'y' }])
})

test('code colouring: kinds of token and line ranges', () => {
  const kinds = (line, lang) => tokens(line, lang).filter((t) => t.kind).map((t) => t.kind)
  assert.deepEqual(kinds('public class Hola {'), ['key', 'key', 'type'])
  assert.deepEqual(kinds('String s = "hola"; // nota'), ['type', 'string', 'comment'])
  assert.deepEqual(kinds('@GetMapping("/a")'), ['mark', 'string'])
  assert.equal(tokens('server.port=9090', 'props').map((t) => t.text).join(''), 'server.port=9090')
  assert.deepEqual([...lineSet('1,3-5')], [1, 3, 4, 5])
  assert.equal(lineSet('').size, 0)
})
