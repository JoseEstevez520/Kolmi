import assert from 'node:assert/strict'
import test from 'node:test'
import { conceptFromHref, wordAround } from '../src/lib/explore-concepts.js'

test('wordAround finds the word at an offset, edges included', () => {
  const text = 'El nacimiento de Jesús, según Lucas.'
  assert.equal(wordAround(text, 6).text, 'nacimiento')
  assert.equal(wordAround(text, 3).text, 'nacimiento')
  assert.equal(wordAround(text, 13).text, 'nacimiento')
  assert.equal(wordAround(text, 20).text, 'Jesús')
})

test('wordAround keeps an apostrophed word whole and ignores gaps', () => {
  assert.equal(wordAround("it's well here", 2).text, "it's")
  assert.equal(wordAround("it's well here", 9).text, 'well')
  assert.equal(wordAround('a  b', 2), null)
  assert.equal(wordAround('', 0), null)
})

test('conceptFromHref reads the slug', () => {
  assert.equal(conceptFromHref('concept:natividad'), 'natividad')
  assert.equal(conceptFromHref('https://x.test'), null)
})
