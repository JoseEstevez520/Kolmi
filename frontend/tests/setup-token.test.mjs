import assert from 'node:assert/strict'
import { test } from 'node:test'
import { forgetSetup, rememberedSetup, rememberSetup } from '../src/lib/setup.js'

function memoryStorage() {
  const values = new Map()
  return {
    getItem: (key) => (values.has(key) ? values.get(key) : null),
    setItem: (key, value) => values.set(key, String(value)),
    removeItem: (key) => values.delete(key),
  }
}

test('the setup token survives the email confirmation round trip and is forgotten after sign-up', () => {
  const storage = memoryStorage()
  assert.equal(rememberedSetup(storage), '')
  assert.equal(rememberSetup('  secret-token  ', storage), 'secret-token')
  assert.equal(rememberedSetup(storage), 'secret-token')
  forgetSetup(storage)
  assert.equal(rememberedSetup(storage), '')
})

test('the setup token storage survives blocked storage without throwing', () => {
  const broken = {
    getItem() {
      throw new Error('blocked')
    },
    setItem() {
      throw new Error('blocked')
    },
    removeItem() {
      throw new Error('blocked')
    },
  }
  assert.equal(rememberSetup('token', broken), 'token')
  assert.equal(rememberedSetup(broken), '')
  forgetSetup(broken)
})
