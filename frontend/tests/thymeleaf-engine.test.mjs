import assert from 'node:assert/strict'
import { test } from 'node:test'
import { tokens } from '../src/components/routes/highlight.js'
import { flat, html, modelLines, render, source } from '../src/components/routes/beans-thymeleaf/engine.js'
import { meets } from '../src/components/routes/beans-thymeleaf/goals.js'

// The engine is checked on a small template of its own, not on the lesson's: what a lesson teaches
// is data. The expected pages are what a real Spring Boot application (Thymeleaf starter) answers
// for the same template and the same Model, so the stand-in engine stays honest.
const TITLE = { tag: 'h1', text: 'title', sample: 'Sample' }
const PRICE = { tag: 'p', text: 'price', sample: '0' }
const SALE = { tag: 'p', if: 'onSale', body: 'On sale!' }
const NO_SALE = { tag: 'p', unless: 'onSale', body: 'Normal price' }
const LIST = { tag: 'ul', children: [{ tag: 'li', each: ['other', 'others'], text: 'other', sample: 'Another' }] }
const LINK = { tag: 'a', href: '/contact', body: 'Contact' }
const PAGE = [TITLE, PRICE, SALE, LIST, LINK]
const MODEL = { title: 'Keyboard', price: 49, onSale: true, others: ['Mouse', 'Screen'] }
const HEADER = [{ tag: 'a', href: '/home', body: 'Home' }]
const FRAGMENTS = { 'fragments :: header': [{ tag: 'header', children: HEADER }] }

const page = (model, nodes = PAGE) => flat(render(nodes, model, FRAGMENTS))
const { title, ...noTitle } = MODEL

test('thymeleaf: the source is written from the same tree that is rendered', () => {
  assert.equal(source(PAGE).split('\n')[0], '<h1 th:text="${title}">Sample</h1>')
  assert.ok(source(PAGE).includes('<li th:each="other : ${others}" th:text="${other}">Another</li>'))
  assert.ok(source(PAGE).includes('<a th:href="@{/contact}">Contact</a>'))
})

test('thymeleaf: th:text fills the tag, and a missing datum leaves it empty, without an error', () => {
  assert.deepEqual(page(MODEL).slice(0, 2), ['h1:Keyboard', 'p:49'])
  assert.equal(page(noTitle)[0], 'h1:')
  assert.equal(page({ Title: 'Keyboard', ...noTitle })[0], 'h1:')
  assert.equal(page({ ...MODEL, title: null })[0], 'h1:')
  assert.deepEqual(page({}), ['h1:', 'p:', 'ul:', 'a:Contact@/contact'])
})

test('thymeleaf: th:if and th:unless remove the tag, and a missing datum counts as false', () => {
  assert.ok(page(MODEL).includes('p:On sale!'))
  assert.ok(!page({ ...MODEL, onSale: false }).includes('p:On sale!'))
  const { onSale, ...without } = MODEL
  assert.ok(!page(without).includes('p:On sale!'))
  assert.deepEqual(page({ onSale: true }, [NO_SALE]), [])
  assert.deepEqual(page({ onSale: false }, [NO_SALE]), ['p:Normal price'])
  assert.deepEqual(page({}, [NO_SALE]), ['p:Normal price'])
})

test('thymeleaf: th:each makes one tag per element, none for an empty or missing list', () => {
  const lis = (m) => page(m).filter((x) => x.startsWith('li:'))
  assert.deepEqual(lis(MODEL), ['li:Mouse', 'li:Screen'])
  assert.equal(lis({ ...MODEL, others: ['a', 'b', 'c'] }).length, 3)
  assert.equal(lis({ ...MODEL, others: [] }).length, 0)
  assert.equal(lis({ ...MODEL, others: undefined }).length, 0)
})

test('thymeleaf: th:replace brings the fragment with its own tag, and no th: mark reaches the browser', () => {
  const nodes = [{ tag: 'div', replace: 'fragments :: header' }, { tag: 'h1', text: 'title', sample: 'S' }]
  assert.deepEqual(page(MODEL, nodes), ['header>', 'a:Home@/home', 'h1:Keyboard'])
  assert.ok(!html(render(PAGE, MODEL)).includes('th:'))
  assert.ok(html(render(PAGE, MODEL)).includes('<a href="/contact">Contact</a>'))
})

test('thymeleaf: the controller lines that fill a Model', () => {
  assert.deepEqual(modelLines({ title: 'Mouse', price: 25, onSale: false, others: ['Keyboard'] }), [
    'model.addAttribute("title", "Mouse");',
    'model.addAttribute("price", 25);',
    'model.addAttribute("onSale", false);',
    'model.addAttribute("others", List.of("Keyboard"));',
  ])
})

test('lab goals: conditions on the page that comes out', () => {
  const els = render(PAGE, MODEL)
  assert.ok(meets([{ at: 0, text: 'Keyboard' }, { at: 1, text: '49' }], els))
  assert.ok(!meets([{ at: 0, text: 'Mouse' }], els))
  assert.ok(meets([{ at: 0, tag: 'h1', text: 'Keyboard' }], els))
  assert.ok(!meets([{ none: { text: 'On sale!' } }], els))
  assert.ok(meets([{ none: { text: 'On sale!' } }], render(PAGE, { ...MODEL, onSale: false })))
  assert.ok(meets([{ children: { tag: 'ul', n: 2 } }], els))
  assert.ok(meets([{ children: { tag: 'ul', n: 0 } }], render(PAGE, { ...MODEL, others: [] })))
  assert.ok(meets([{ at: 0, tag: 'h1', text: '' }], render(PAGE, noTitle)))
  assert.ok(!meets([{ at: 5, text: 'x' }], els))
})

test('highlight: a template shows its tags, th: marks and values apart', () => {
  const kinds = tokens('<h1 th:text="${title}">Sample</h1>', 'thymeleaf').filter((t) => t.kind).map((t) => `${t.kind}:${t.text}`)
  assert.deepEqual(kinds, ['key:<h1', 'mark:th:text', 'string:"${title}"', 'key:>', 'key:</h1', 'key:>'])
})
