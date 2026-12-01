import assert from 'node:assert/strict'
import { test } from 'node:test'
import { handle, normalize } from '../src/components/routes/datos-direccion/engine.js'
import { meets } from '../src/components/routes/datos-direccion/goals.js'

// The expected answers are what a real Spring Boot application gave for the same shape of route and the
// same addresses (a hole of the route with an int, and a query with a default and a required int), so the
// stand-in stays honest. The routes here are neutral on purpose: the lesson's own live with its data.
const routes = [
  { name: 'one', path: '/a/{id}', params: [{ name: 'id', from: 'path', type: 'int' }], reply: 'A {id}' },
  {
    name: 'many',
    path: '/b',
    params: [
      { name: 'kind', from: 'query', type: 'String', default: 'all' },
      { name: 'n', from: 'query', type: 'int' },
    ],
    reply: '{n} of {kind}',
  },
  { name: 'wrong', path: '/c/{id}', params: [{ name: 'code', from: 'path', type: 'int' }], reply: 'C {code}' },
  { name: 'named', path: '/d/{id}', params: [{ name: 'code', from: 'path', type: 'int', key: 'id' }], reply: 'D {code}' },
  { name: 'free', path: '/e', params: [{ name: 'k', from: 'query', type: 'String', required: false }], reply: 'k={k}' },
]
const answer = (url) => {
  const r = handle(routes, url)
  return [r.status, r.body]
}

test('address: a hole takes one whole piece of the route, and the route has to match exactly', () => {
  assert.deepEqual(answer('/a/7'), [200, 'A 7'])
  assert.equal(handle(routes, '/a').status, 404)
  assert.equal(handle(routes, '/a/').status, 404)
  assert.equal(handle(routes, '/a/7/').status, 404)
  assert.equal(handle(routes, '/a/7/8').status, 404)
  assert.equal(handle(routes, '/A/7').status, 404)
  assert.equal(handle(routes, '/nothing').status, 404)
})

test('address: what is typed is text, and the type of the parameter decides if it is accepted', () => {
  assert.deepEqual(answer('/a/-3'), [200, 'A -3'])
  assert.deepEqual(answer('/a/007'), [200, 'A 7'])
  for (const bad of ['/a/abc', '/a/7.5', '/a/99999999999', '/a/%20']) {
    const r = handle(routes, bad)
    assert.equal(r.status, 400, bad)
    assert.equal(r.why.kind, 'not-number', bad)
    assert.equal(r.route, 'one')
  }
})

test('address: the query is not part of the route, and what nobody reads is ignored', () => {
  assert.deepEqual(answer('/a/7?other=1'), [200, 'A 7'])
  assert.deepEqual(answer('/b?n=2&other=1'), [200, '2 of all'])
  assert.equal(handle(routes, '/b/?n=2').status, 404)
  assert.deepEqual(answer('/b?n=2#anything'), [200, '2 of all'])
})

test('address: a datum of the query is mandatory unless it has a default or is optional', () => {
  assert.deepEqual(answer('/b?kind=x&n=3'), [200, '3 of x'])
  assert.deepEqual(answer('/b?n=3&kind=x'), [200, '3 of x'])
  const missing = handle(routes, '/b?kind=x')
  assert.equal(missing.status, 400)
  assert.deepEqual(missing.why, { kind: 'missing', param: 'n', key: 'n' })
  assert.equal(handle(routes, '/b?n=').status, 400)
  assert.equal(handle(routes, '/b?n=x').status, 400)
  assert.deepEqual(answer('/b?kind=&n=1'), [200, '1 of all']) // an empty datum counts as missing when there is a default
  assert.deepEqual(answer('/e'), [200, 'k=null'])
  assert.deepEqual(answer('/e?k=v'), [200, 'k=v'])
})

test('address: spaces, plus signs and percent codes are read as the browser sends them', () => {
  assert.deepEqual(answer('/b?kind=a+b&n=1'), [200, '1 of a b'])
  assert.deepEqual(answer('/b?kind=a%20b&n=1'), [200, '1 of a b'])
  assert.deepEqual(answer('/b?n=+4'), [200, '4 of all']) // Spring trims the spaces around a number
  assert.deepEqual(answer('/b?n=4&n=5'), [200, '4 of all']) // a repeated datum gives a number the first one
})

test('address: a parameter that names something the route does not have is the code\'s fault', () => {
  const wrong = handle(routes, '/c/5')
  assert.equal(wrong.status, 500)
  assert.equal(wrong.why.kind, 'no-hole')
  assert.deepEqual(answer('/d/5'), [200, 'D 5']) // the name written in the mark joins them
})

test('address: the parameters say where each value came from', () => {
  const r = handle(routes, '/b?n=3')
  assert.deepEqual(r.args.map((a) => [a.name, a.value, a.source]), [['kind', 'all', 'default'], ['n', 3, 'query']])
  assert.equal(handle(routes, '/a/9').args[0].source, 'path')
  assert.equal(normalize(' a/b '), '/a/b')
})

test('address: a goal holds when what the application answers meets all of its conditions', () => {
  const r = handle(routes, '/b?n=3')
  assert.ok(meets({ status: 200, route: 'many', args: { n: 3 }, defaulted: ['kind'] }, r))
  assert.ok(!meets({ args: { n: 4 } }, r))
  assert.ok(!meets({ defaulted: ['n'] }, r))
  assert.ok(meets({ status: 400, why: 'missing' }, handle(routes, '/b')))
})
