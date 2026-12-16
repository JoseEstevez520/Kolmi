import assert from 'node:assert/strict'
import test from 'node:test'
import { createSSRApp, h } from 'vue'
import { renderToString } from 'vue/server-renderer'
import { createI18n } from 'vue-i18n'
import { createServer } from 'vite'
import en from '../src/locales/en.js'
import es from '../src/locales/es.js'

test('Explore ask, related and setup choices are icons with accessible labels', async () => {
  const server = await createServer({
    server: { middlewareMode: true },
    appType: 'custom',
    logLevel: 'error',
  })
  try {
    const [Ask, Related, Setup] = await Promise.all([
      server.ssrLoadModule('/src/components/explore/ExploreAsk.vue'),
      server.ssrLoadModule('/src/components/explore/ExploreRelated.vue'),
      server.ssrLoadModule('/src/components/explore/ExploreSetup.vue'),
    ])
    const i18n = createI18n({
      legacy: false,
      locale: 'en',
      fallbackLocale: 'en',
      messages: { en, es },
    })
    const app = createSSRApp({
      render: () =>
        h('div', [
          h(Ask.default, {
            ask: {
              axis: 'density',
              prompt: 'Less text here?',
              options: [
                { label: 'Less', value: 'concise' },
                { label: 'More', value: 'rich' },
              ],
            },
          }),
          h(Related.default, {
            related: [
              { title: 'Neuron', icon: 'network', relation: 'part_of' },
              { title: 'Mystery', relation: 'future' },
            ],
          }),
          h(Setup.default, { open: true, first: false, prefs: {} }),
        ]),
    })
    app.use(i18n)
    const html = await renderToString(app)
    const labels = [...html.matchAll(/aria-label="([^"]*)"/g)].map((match) => match[1])
    for (const label of [
      'Less text here?',
      'Less',
      'More',
      'Related',
      'Neuron · part of',
      'Mystery · future',
      'Format',
      'Text first',
      'Visual first',
      'Depth',
      'Overview',
      'Balanced',
      'Deep',
      'Density',
      'Concise',
      'Rich',
      'Pace',
      'Calm',
      'Steady',
      'Fast',
    ]) {
      assert.ok(labels.includes(label), `missing aria-label: ${label}`)
    }
    assert.doesNotMatch(html, />Less</)
    assert.doesNotMatch(html, />More</)
    assert.doesNotMatch(html, />Format</)
    assert.match(html, /lucide-minus/)
    assert.match(html, /lucide-plus/)
    assert.match(html, /lucide-puzzle/)
    assert.match(html, /lucide-circle-dot/)
  } finally {
    await server.close()
  }
})
