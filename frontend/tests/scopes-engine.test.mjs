import assert from 'node:assert/strict'
import { test } from 'node:test'
import { facts, run, start } from '../src/components/routes/scopes/engine.js'

// The expected answers are what a real Spring Boot application gave for the same beans and the same
// requests (a bean with a name, a controller that takes it in its constructor), under each scope.
const ana = { id: 'ana', name: 'Ana' }
const jose = { id: 'jose', name: 'Jose' }
const people = [ana, jose]
const replies = { entrar: 'in {nombre}', perfil: 'profile of {nombre}' }
const play = (scope, calls) => calls.reduce((s, [who, route]) => run(s, who, route, replies), start(scope))
const sequence = [[ana, 'entrar'], [jose, 'entrar'], [ana, 'perfil'], [jose, 'perfil']]
const answers = (s) => s.log.map((e) => e.reply)

test('singleton: one object for everybody, and the last name wins', () => {
  const s = play('singleton', sequence)
  assert.deepEqual(answers(s), ['in Ana', 'in Jose', 'profile of Jose', 'profile of Jose'])
  assert.equal(s.created, 1)
})

test('prototype: the controller asked once, so it is the same object for everybody', () => {
  const s = play('prototype', sequence)
  assert.deepEqual(answers(s), ['in Ana', 'in Jose', 'profile of Jose', 'profile of Jose'])
  assert.equal(s.created, 1)
})

test('request: a new object per request, so nothing is remembered', () => {
  const s = play('request', sequence)
  assert.deepEqual(answers(s), ['in Ana', 'in Jose', 'profile of null', 'profile of null'])
  assert.equal(s.created, 4)
  assert.equal(s.objects.filter((o) => !o.gone).length, 1)
})

test('session: one object per person', () => {
  const s = play('session', sequence)
  assert.deepEqual(answers(s), ['in Ana', 'in Jose', 'profile of Ana', 'profile of Jose'])
  assert.equal(s.created, 2)
})

test('facts: what each scope lets happen', () => {
  const f = (scope) => facts(play(scope, sequence), people, replies)
  assert.deepEqual(f('singleton'), { shared: true, mixed: true, forgot: false, kept: false, distinct: false })
  assert.deepEqual(f('prototype'), f('singleton'))
  assert.deepEqual(f('request'), { shared: false, mixed: false, forgot: true, kept: false, distinct: true })
  assert.deepEqual(f('session'), { shared: false, mixed: false, forgot: false, kept: true, distinct: false })
})

test('facts: a name that is not mixed up needs the other person to have come in between', () => {
  const s = play('singleton', [[ana, 'entrar'], [ana, 'perfil']])
  assert.deepEqual(facts(s, people, replies), { shared: false, mixed: false, forgot: false, kept: false, distinct: false })
})
