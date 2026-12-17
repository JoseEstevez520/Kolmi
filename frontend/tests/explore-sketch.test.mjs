import assert from 'node:assert/strict'
import { mkdtemp, rm, symlink, writeFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import test, { after, afterEach } from 'node:test'
import { fileURLToPath, pathToFileURL } from 'node:url'

// A small browser for mounting the real components and clicking them. Set it up before Vite
// loads anything that might pull Vue's DOM runtime.
const { Window } = await import('happy-dom')
const win = new Window({ url: 'http://localhost/explore' })
const globals = [
  'document', 'navigator', 'location', 'history', 'localStorage', 'sessionStorage',
  'HTMLElement', 'Element', 'Node', 'NodeFilter', 'SVGElement', 'Text', 'Comment',
  'Event', 'MouseEvent', 'KeyboardEvent', 'CustomEvent', 'PointerEvent', 'FocusEvent', 'InputEvent',
  'getComputedStyle', 'requestAnimationFrame', 'cancelAnimationFrame', 'ResizeObserver',
  'MutationObserver', 'IntersectionObserver', 'ShadowRoot', 'DocumentFragment', 'Document',
  'HTMLAnchorElement', 'HTMLButtonElement', 'HTMLInputElement', 'HTMLTextAreaElement',
  'HTMLSelectElement', 'HTMLImageElement', 'HTMLDivElement', 'HTMLSpanElement',
  'HTMLTemplateElement', 'HTMLSlotElement', 'HTMLDialogElement', 'HTMLFormElement',
  'HTMLIFrameElement', 'HTMLStyleElement', 'HTMLScriptElement', 'Range', 'Selection',
  'DOMRect', 'DOMTokenList', 'CSSStyleDeclaration', 'DOMImplementation', 'XMLSerializer',
  'DOMParser', 'File', 'FileReader', 'Image', 'scrollTo', 'matchMedia', 'queueMicrotask',
]
for (const key of globals) {
  if (win[key] === undefined) continue
  try {
    const value = win[key]
    globalThis[key] =
      typeof value === 'function' &&
      ['getComputedStyle', 'matchMedia', 'scrollTo', 'requestAnimationFrame', 'cancelAnimationFrame'].includes(key)
        ? value.bind(win)
        : value
  } catch {
    // Some globals are read-only.
  }
}
globalThis.window = win
globalThis.self = win
Object.defineProperty(globalThis, 'navigator', { value: win.navigator, configurable: true })

const frontend = fileURLToPath(new URL('..', import.meta.url))
const outDir = await mkdtemp(join(tmpdir(), 'kolmi-sketch-'))
const entry = join(outDir, 'entry.js')
const supabaseStub = join(outDir, 'supabase-stub.js')
const source = (path) => join(frontend, 'src', path)
await writeFile(
  supabaseStub,
  `export function createClient() {
  const auth = {
    getSession: async () => ({ data: { session: null } }),
    onAuthStateChange: () => ({ data: { subscription: { unsubscribe() {} } } }),
    refreshSession: async () => ({ data: { session: null } }),
    stopAutoRefresh() {},
  }
  return { auth }
}`,
)
await writeFile(
  entry,
  [
    `export { default as ExploreSources } from ${JSON.stringify(source('components/explore/ExploreSources.vue'))}`,
    `export { default as ExploreRelated } from ${JSON.stringify(source('components/explore/ExploreRelated.vue'))}`,
    `export { default as ExploreView } from ${JSON.stringify(source('views/ExploreView.vue'))}`,
    `export { createExploreStore } from ${JSON.stringify(source('lib/explore.js'))}`,
    `export { createFixtureTransport } from ${JSON.stringify(source('lib/explore-fixtures.js'))}`,
  ].join('\n'),
)
const vuePlugin = (await import('@vitejs/plugin-vue')).default
const { build } = await import('vite')
await build({
  configFile: false,
  root: frontend,
  logLevel: 'error',
  plugins: [vuePlugin()],
  resolve: { alias: { '@supabase/supabase-js': supabaseStub } },
  define: {
    __VUE_I18N_FULL_INSTALL__: true,
    __VUE_I18N_LEGACY_API__: false,
    __INTLIFY_PROD_DEVTOOLS__: false,
  },
  build: {
    outDir,
    emptyOutDir: false,
    minify: false,
    cssCodeSplit: false,
    lib: { entry, formats: ['es'], fileName: 'harness' },
    rollupOptions: {
      external: (id) =>
        !id.startsWith('.') && !id.startsWith('/') && !id.startsWith('\0') && !id.includes('?url'),
    },
  },
})
await symlink(join(frontend, 'node_modules'), join(outDir, 'node_modules'))

const { createApp, h, nextTick } = await import('vue')
const { createI18n } = await import('vue-i18n')
const { createRouter, createMemoryHistory } = await import('vue-router')
const en = (await import('../src/locales/en.js')).default
const es = (await import('../src/locales/es.js')).default
const { createExploreStore, createFixtureTransport, ExploreRelated, ExploreSources, ExploreView } =
  await import(pathToFileURL(join(outDir, 'harness.js')).href)

const apps = []

function unmountAll() {
  for (const { app, el } of apps.splice(0)) {
    app.unmount()
    el.remove()
  }
  document.body.innerHTML = ''
}

afterEach(() => {
  unmountAll()
})

after(async () => {
  unmountAll()
  await win.happyDOM.abort()
  await rm(outDir, { recursive: true, force: true })
})

function mount(component, props = {}, { router = null, i18n = null } = {}) {
  const el = document.createElement('div')
  document.body.appendChild(el)
  const app = createApp({ render: () => h(component, props) })
  app.use(i18n || createI18n({ legacy: false, locale: 'en', fallbackLocale: 'en', messages: { en, es } }))
  if (router) app.use(router)
  app.mount(el)
  apps.push({ app, el })
  return { app, el }
}

async function waitFor(check, timeout = 2500) {
  const start = Date.now()
  for (;;) {
    if (check()) return
    if (Date.now() - start > timeout) throw new Error('Timed out waiting for the UI')
    await new Promise((resolve) => setTimeout(resolve, 10))
  }
}

async function sketchStore() {
  const transport = createFixtureTransport({ tick: 0, statusTick: 0, visualTick: 0 })
  const steps = []
  const originalStep = transport.step
  transport.step = (params, onEvent, signal) => {
    steps.push(params)
    return originalStep(params, onEvent, signal)
  }
  const store = createExploreStore(transport, { slowMs: 0, errorMs: 0 })
  await store.loadSession('fixture-neuro')
  store.openView('v-neuro')
  return { store, steps }
}

async function exploreRouter() {
  const router = createRouter({
    history: createMemoryHistory(),
    routes: [
      { path: '/', name: 'home', component: { render: () => h('div') } },
      { path: '/explore', name: 'explore', component: { render: () => h('div') } },
      { path: '/explore/:sessionId', name: 'explore-session', component: { render: () => h('div') } },
    ],
  })
  await router.push('/explore')
  await router.isReady()
  return router
}

const PARAGRAPH =
  'The nervous system is a network of cells that carries signals through the body. A synapse lets one neuron pass a signal to the next, and whole circuits turn those signals into behaviour.'

test('a concept link opens Curio with its paragraph, and See more sends a deeper span step', async () => {
  const { store, steps } = await sketchStore()
  const readerCalls = []
  const readerStream = async (text, context, { onText, onTextDone }) => {
    readerCalls.push({ text, context })
    const answer = `**${text}** is one of the key concepts in this view.`
    onText(answer)
    onTextDone?.()
    return answer
  }
  const router = await exploreRouter()
  mount(ExploreView, { store, readerStream }, { router })
  await waitFor(() => document.querySelector('a[href="concept:synapse"]'))

  const link = document.querySelector('a[href="concept:synapse"]')
  const click = new MouseEvent('click', { bubbles: true, cancelable: true })
  link.dispatchEvent(click)
  assert.equal(click.defaultPrevented, true)
  await waitFor(() => readerCalls.length === 1)
  assert.deepEqual(readerCalls[0], { text: 'synapse', context: PARAGRAPH })
  await waitFor(() => document.body.textContent.includes('one of the key concepts'))
  const seeMore = document.querySelector('button[aria-label="See more"]')
  assert.ok(seeMore)

  seeMore.click()
  await waitFor(() => steps.length === 1)
  assert.equal(steps[0].gesture, 'deeper')
  assert.deepEqual(steps[0].piece, { kind: 'span', ref: 'synapse', text: PARAGRAPH })
  await waitFor(() => !store.state.streaming)
})

test('a concept link opens Curio on the word shown, not on its slug, with no Explore button', async () => {
  const { store } = await sketchStore()
  const readerCalls = []
  const readerStream = async (text, _context, { onText, onTextDone }) => {
    readerCalls.push(text)
    onText('A note.')
    onTextDone?.()
    return 'A note.'
  }
  const router = await exploreRouter()
  mount(ExploreView, { store, readerStream }, { router })
  await waitFor(() => document.querySelector('a[href="concept:synapse"]'))

  const link = document.querySelector('a[href="concept:synapse"]')
  link.textContent = 'nerve junction'
  link.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }))
  await waitFor(() => readerCalls.length === 1)
  assert.deepEqual(readerCalls, ['nerve junction'])
  await waitFor(() => document.body.textContent.includes('A note.'))
  assert.ok(document.body.textContent.includes('nerve junction'))
  assert.equal(document.body.textContent.includes('Explore →'), false)
  assert.equal(document.querySelector('[data-explore-gesture-bar]'), null)
  await waitFor(() => !store.state.streaming)
})

test('right-click and Shift+F10 open the piece menu and run its gesture on that piece', async () => {
  const { store, steps } = await sketchStore()
  const router = await exploreRouter()
  mount(ExploreView, { store, readerStream: async () => '' }, { router })
  await waitFor(() => document.querySelector('[data-explore-piece]'))
  await waitFor(() => document.querySelector('[data-explore-related="Neuron"]'))

  const block = document.querySelector('[data-explore-piece]')
  block.dispatchEvent(
    new MouseEvent('contextmenu', { bubbles: true, cancelable: true, button: 2, clientX: 180, clientY: 120 }),
  )
  await waitFor(() => document.querySelector('[role="menu"]'))
  const labels = [...document.querySelectorAll('[role="menuitem"]')].map((item) => item.textContent.trim())
  for (const label of ['Deeper', 'Beside', 'Compare with…', 'What if…', 'Rewrite', 'I know this']) {
    assert.ok(labels.includes(label), `missing menu item: ${label}`)
  }
  const rewrite = [...document.querySelectorAll('[role="menuitem"]')].find(
    (item) => item.textContent.trim() === 'Rewrite',
  )
  rewrite.click()
  await waitFor(() => steps.length === 1)
  assert.equal(steps[0].gesture, 'rewrite')
  assert.equal(steps[0].piece.kind, 'block')
  assert.equal(steps[0].piece.ref, block.getAttribute('data-explore-piece'))
  assert.ok(steps[0].piece.text.length > 0)
  await waitFor(() => !store.state.streaming)
  await waitFor(() => !document.querySelector('[role="menu"]'))

  const card = document.querySelector('[data-explore-related="Neuron"]')
  card.dispatchEvent(
    new MouseEvent('contextmenu', { bubbles: true, cancelable: true, button: 2, clientX: 220, clientY: 320 }),
  )
  await waitFor(() => document.querySelector('[role="menu"]'))
  const beside = [...document.querySelectorAll('[role="menuitem"]')].find(
    (item) => item.textContent.trim() === 'Beside',
  )
  beside.click()
  await waitFor(() => steps.length === 2)
  assert.equal(steps[1].gesture, 'beside')
  assert.deepEqual(steps[1].piece, { kind: 'related', ref: 'Neuron', text: 'Neuron' })
  await waitFor(() => !store.state.streaming)
  await waitFor(() => !document.querySelector('[role="menu"]'))

  const nextBlock = document.querySelector('[data-explore-piece]')
  nextBlock.focus()
  nextBlock.dispatchEvent(
    new KeyboardEvent('keydown', { key: 'F10', shiftKey: true, bubbles: true, cancelable: true }),
  )
  await waitFor(() => document.querySelector('[role="menu"]'))
})

test('sources open a popover with title, domain, date and only https links', async () => {
  mount(ExploreSources, {
    sources: [
      { title: 'Paper', url: 'https://www.example.com/paper', kind: 'paper', date: '2024-01-02' },
      { title: 'Insecure', url: 'http://example.com/old', kind: 'web' },
    ],
  })
  await waitFor(() => document.querySelector('button[aria-label="Sources (2)"]'))
  document.querySelector('button[aria-label="Sources (2)"]').click()
  await waitFor(() => document.querySelector('[data-elastic-popover]'))
  const popover = document.querySelector('[data-elastic-popover]')
  assert.match(popover.textContent, /Paper/)
  assert.match(popover.textContent, /example\.com · 2024-01-02/)
  assert.match(popover.textContent, /Insecure/)
  const links = [...popover.querySelectorAll('a')].map((link) => link.getAttribute('href'))
  assert.deepEqual(links, ['https://www.example.com/paper'])
})

test('branch cards show a blurb, tolerate one missing, and open on click', async () => {
  let opened = null
  mount(
    ExploreRelated,
    {
      related: [
        { title: 'Neuron', icon: 'network', relation: 'part_of', blurb: 'The cell that carries signals' },
        { title: 'Mystery', relation: 'future' },
      ],
      onOpen: ({ item }) => {
        opened = item
      },
    },
    {
      i18n: createI18n({
        legacy: false,
        locale: 'en',
        fallbackLocale: 'en',
        messages: { en: { explore: { related: 'Related', relations: { part_of: 'part of' } } } },
      }),
    },
  )
  await nextTick()
  const cards = [...document.querySelectorAll('[data-explore-related]')]
  assert.equal(cards.length, 2)
  assert.match(cards[0].textContent, /The cell that carries signals/)
  assert.equal(cards[0].getAttribute('aria-label'), 'Neuron · part of')
  assert.doesNotMatch(cards[1].textContent, /future/)
  cards[0].click()
  assert.equal(opened?.title, 'Neuron')
})

test('a left click asks Curio about a table cell; right-click gestures act on that cell', async () => {
  const { store, steps } = await sketchStore()
  const router = await exploreRouter()
  const asked = []
  const readerStream = async (selection, _context, { onText, onTextDone }) => {
    asked.push(selection)
    onText('A note.')
    onTextDone?.()
    return 'A note.'
  }
  mount(ExploreView, { store, readerStream }, { router })
  await waitFor(() => document.querySelector('table td[data-explore-part="cell"]'))

  const cell = document.querySelector('table td[data-explore-part="cell"]')
  cell.dispatchEvent(new MouseEvent('click', { bubbles: true, cancelable: true }))
  await waitFor(() => asked.length === 1)
  assert.deepEqual(asked, ['Molecules'])
  assert.equal(cell.getAttribute('data-explore-selected'), null)
  assert.equal(document.querySelector('[data-explore-gesture-bar]'), null)
  assert.equal(document.body.textContent.includes('Explore →'), false)
  assert.equal(steps.length, 0)

  cell.dispatchEvent(
    new MouseEvent('contextmenu', { bubbles: true, cancelable: true, button: 2, clientX: 200, clientY: 200 }),
  )
  await waitFor(() => document.querySelector('[role="menu"]'))
  const whatIf = [...document.querySelectorAll('[role="menuitem"]')].find(
    (item) => item.textContent.trim() === 'What if…',
  )
  whatIf.click()
  await waitFor(() => steps.length === 1)
  assert.equal(steps[0].gesture, 'what_if')
  assert.equal(steps[0].piece.kind, 'block')
  assert.equal(steps[0].piece.grain, 'cell')
  assert.equal(steps[0].piece.locator, 'r0:c0')
  assert.equal(steps[0].piece.label, 'Molecules')
  await waitFor(() => !store.state.streaming)
})

test('menu hides gestures that make no sense on related cards and concepts', async () => {
  const { store } = await sketchStore()
  const router = await exploreRouter()
  mount(ExploreView, { store, readerStream: async () => '' }, { router })
  await waitFor(() => document.querySelector('[data-explore-related="Neuron"]'))
  await waitFor(() => document.querySelector('a[href="concept:synapse"]'))

  const card = document.querySelector('[data-explore-related="Neuron"]')
  card.dispatchEvent(
    new MouseEvent('contextmenu', { bubbles: true, cancelable: true, button: 2, clientX: 200, clientY: 200 }),
  )
  await waitFor(() => document.querySelector('[role="menu"]'))
  assert.deepEqual(
    [...document.querySelectorAll('[role="menuitem"]')].map((item) => item.textContent.trim()),
    ['Deeper', 'Beside'],
  )
  document.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }))
  await waitFor(() => !document.querySelector('[role="menu"]'))

  document.querySelector('a[href="concept:synapse"]').dispatchEvent(
    new MouseEvent('contextmenu', { bubbles: true, cancelable: true, button: 2, clientX: 200, clientY: 200 }),
  )
  await waitFor(() => document.querySelector('[role="menu"]'))
  const labels = [...document.querySelectorAll('[role="menuitem"]')].map((item) => item.textContent.trim())
  assert.ok(labels.includes('Deeper') && labels.includes('Beside'))
  assert.ok(!labels.includes('What if…') && !labels.includes('Rewrite') && !labels.includes('I know this'))
})

test('a failed action shows an error with a retry that runs it again', async () => {
  const transport = createFixtureTransport({ tick: 0, statusTick: 0, visualTick: 0 })
  let calls = 0
  const actualStep = transport.step
  transport.step = (params, onEvent, signal) => {
    calls += 1
    if (calls === 1) {
      onEvent('error', { type: 'error', message: 'Simulated failure.' })
      return Promise.resolve()
    }
    return actualStep(params, onEvent, signal)
  }
  const store = createExploreStore(transport, { slowMs: 0, errorMs: 0 })
  await store.loadSession('fixture-neuro')
  store.openView('v-neuro')
  const router = await exploreRouter()
  mount(ExploreView, { store, readerStream: async () => '' }, { router })
  await waitFor(() => document.querySelector('table td[data-explore-part="cell"]'))

  const cell = document.querySelector('table td[data-explore-part="cell"]')
  cell.dispatchEvent(
    new MouseEvent('contextmenu', { bubbles: true, cancelable: true, button: 2, clientX: 200, clientY: 200 }),
  )
  await waitFor(() => document.querySelector('[role="menu"]'))
  ;[...document.querySelectorAll('[role="menuitem"]')]
    .find((item) => item.textContent.trim() === 'Rewrite')
    .click()
  await waitFor(() => document.querySelector('[role="alert"]'))
  assert.match(document.querySelector('[role="alert"]').textContent, /Simulated failure/)
  const retry = document.querySelector('button[aria-label="Try again"]')
  assert.ok(retry)
  retry.click()
  await waitFor(() => calls === 2)
  await waitFor(() => !document.querySelector('[role="alert"]'))
  await waitFor(() => !store.state.streaming)
})

