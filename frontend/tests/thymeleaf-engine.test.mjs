import assert from 'node:assert/strict'
import { test } from 'node:test'
import { tokens } from '../src/components/routes/highlight.js'
import { flat, html, modelLines, render, source } from '../src/routes-content/spring-boot/thymeleaf/engine.js'
import { CABECERA, FRAGMENTOS, OFERTA, OFERTA_MODEL, SIN_AVISO } from '../src/routes-content/spring-boot/thymeleaf/templates.js'

// The expected pages below are what a real Spring Boot application (Thymeleaf starter) answered
// for the same template and the same Model, so the stand-in engine stays honest.
const page = (model, nodes = OFERTA) => flat(render(nodes, model, FRAGMENTOS))
const { producto, ...noProducto } = OFERTA_MODEL

test('thymeleaf: the source is written from the same tree that is rendered', () => {
  assert.equal(source(OFERTA).split('\n')[0], '<h1 th:text="${producto}">Producto</h1>')
  assert.ok(source(OFERTA).includes('<li th:each="parecido : ${parecidos}" th:text="${parecido}">Otro</li>'))
  assert.ok(source(OFERTA).includes('<a th:href="@{/contacto}">Contacto</a>'))
})

test('thymeleaf: th:text fills the tag, and a missing datum leaves it empty, without an error', () => {
  assert.deepEqual(page(OFERTA_MODEL).slice(0, 2), ['h1:Teclado', 'p:49'])
  assert.equal(page(noProducto)[0], 'h1:')
  assert.equal(page({ Producto: 'Teclado', ...noProducto })[0], 'h1:')
  assert.equal(page({ ...OFERTA_MODEL, producto: null })[0], 'h1:')
  assert.deepEqual(page({}), ['h1:', 'p:', 'ul:', 'a:Contacto@/contacto'])
})

test('thymeleaf: th:if and th:unless remove the tag, and a missing datum counts as false', () => {
  assert.ok(page(OFERTA_MODEL).includes('p:¡En oferta!'))
  assert.ok(!page({ ...OFERTA_MODEL, enOferta: false }).includes('p:¡En oferta!'))
  const { enOferta, ...sin } = OFERTA_MODEL
  assert.ok(!page(sin).includes('p:¡En oferta!'))
  assert.deepEqual(page({ enOferta: true }, [SIN_AVISO]), [])
  assert.deepEqual(page({ enOferta: false }, [SIN_AVISO]), ['p:Precio normal'])
  assert.deepEqual(page({}, [SIN_AVISO]), ['p:Precio normal'])
})

test('thymeleaf: th:each makes one tag per element, none for an empty or missing list', () => {
  const lis = (m) => page(m).filter((x) => x.startsWith('li:'))
  assert.deepEqual(lis(OFERTA_MODEL), ['li:Ratón', 'li:Pantalla'])
  assert.equal(lis({ ...OFERTA_MODEL, parecidos: ['a', 'b', 'c'] }).length, 3)
  assert.equal(lis({ ...OFERTA_MODEL, parecidos: [] }).length, 0)
  assert.equal(lis(noProducto && { ...OFERTA_MODEL, parecidos: undefined }).length, 0)
})

test('thymeleaf: th:replace brings the fragment with its own tag, and no th: mark reaches the browser', () => {
  const nodes = [{ tag: 'div', replace: 'fragmentos :: cabecera' }, { tag: 'h1', text: 'producto', sample: 'P' }]
  assert.deepEqual(page(OFERTA_MODEL, nodes), ['header>', 'a:Oferta@/oferta', 'h1:Teclado'])
  assert.ok(!html(render(OFERTA, OFERTA_MODEL)).includes('th:'))
  assert.ok(html(render(OFERTA, OFERTA_MODEL)).includes('<a href="/contacto">Contacto</a>'))
  assert.equal(CABECERA.length, 1)
})

test('thymeleaf: the controller lines that fill a Model', () => {
  assert.deepEqual(modelLines({ producto: 'Ratón', precio: 25, enOferta: false, parecidos: ['Teclado'] }), [
    'model.addAttribute("producto", "Ratón");',
    'model.addAttribute("precio", 25);',
    'model.addAttribute("enOferta", false);',
    'model.addAttribute("parecidos", List.of("Teclado"));',
  ])
})

test('highlight: a template shows its tags, th: marks and values apart', () => {
  const kinds = tokens('<h1 th:text="${producto}">Producto</h1>', 'thymeleaf').filter((t) => t.kind).map((t) => `${t.kind}:${t.text}`)
  assert.deepEqual(kinds, ['key:<h1', 'mark:th:text', 'string:"${producto}"', 'key:>', 'key:</h1', 'key:>'])
})
