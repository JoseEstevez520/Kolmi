import assert from 'node:assert/strict'
import { test } from 'node:test'
import { markVideoWatched, readVideoWatched, watchedKey } from '../src/lib/watched.js'

function memoryStorage() {
  const values = new Map()
  return {
    getItem: (key) => (values.has(key) ? values.get(key) : null),
    setItem: (key, value) => values.set(key, String(value)),
    removeItem: (key) => values.delete(key),
  }
}

test('watched videos are kept separately for each account in the browser', () => {
  const storage = memoryStorage()
  markVideoWatched('user-a', 7, storage)
  assert.equal(readVideoWatched('user-a', storage).has(7), true)
  assert.equal(readVideoWatched('user-b', storage).has(7), false)
  assert.notEqual(watchedKey('user-a'), watchedKey('user-b'))

  markVideoWatched('user-b', 9, storage)
  assert.deepEqual([...readVideoWatched('user-a', storage)], [7])
  assert.deepEqual([...readVideoWatched('user-b', storage)], [9])
})

test('blocked or missing storage does not break the video pill', () => {
  assert.deepEqual([...readVideoWatched('user-a', null)], [])
  const broken = {
    getItem() {
      throw new Error('blocked')
    },
    setItem() {
      throw new Error('blocked')
    },
  }
  assert.deepEqual([...readVideoWatched('user-a', broken)], [])
  markVideoWatched('user-a', 1, broken)
})
