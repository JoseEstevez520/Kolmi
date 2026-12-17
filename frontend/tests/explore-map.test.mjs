import assert from 'node:assert/strict'
import test from 'node:test'
import { createExploreStore, mapEdges } from '../src/lib/explore.js'

const VIEWS = [
  { id: 'v1', parent_id: null, edge: 'start' },
  { id: 'v2', parent_id: 'v1', edge: 'deeper' },
  { id: 'v3', parent_id: 'v2', edge: 'beside' },
]

test('map edges include every parent edge and every session revisit link', () => {
  const links = [{ from: 'v3', to: 'v1', kind: 'asked' }]
  assert.deepEqual(mapEdges(VIEWS, links), [
    { from: 'v1', to: 'v2', kind: 'deeper', label: 'deeper' },
    { from: 'v2', to: 'v3', kind: 'beside', label: 'beside' },
    { from: 'v3', to: 'v1', kind: 'asked', label: 'asked' },
  ])
})

test('map edges skip links to views that are not on the map and self links', () => {
  const links = [
    { from: 'v1', to: 'missing', kind: 'deeper' },
    { from: 'v2', to: 'v2', kind: 'deeper' },
    { from: 'v2', to: 'v1', kind: 'deeper' },
  ]
  assert.deepEqual(
    mapEdges(VIEWS, links).map((edge) => `${edge.from}>${edge.to}`),
    ['v1>v2', 'v2>v3', 'v2>v1'],
  )
})

test('session links from the server are kept in explore state', async () => {
  const session = {
    id: 'sess-1',
    topic: 'Neuroscience',
    regions: [],
    prefs: {},
    trail: ['v1', 'v2'],
    links: [{ from: 'v2', to: 'v1', kind: 'deeper' }],
    created_at: '2026-12-16T09:00:00Z',
  }
  const view = {
    id: 'v1',
    session_id: 'sess-1',
    parent_id: null,
    edge: 'start',
    title: 'Neuroscience',
    icon: 'brain',
    region: 'brain',
    summary: '',
    source: 'root = Page([t])\nt = Text("One.")',
    sources: [],
    related: [],
    ghosts: [],
    known: false,
    position: null,
  }
  const transport = {
    async profile() {
      return { prefs: {}, has_prefs: true }
    },
    async session() {
      return { session, views: [view] }
    },
  }
  const store = createExploreStore(transport, { slowMs: 0, errorMs: 0 })
  await store.loadSession('sess-1')
  assert.deepEqual(store.state.session.links, [{ from: 'v2', to: 'v1', kind: 'deeper' }])
})
