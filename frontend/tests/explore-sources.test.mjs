import assert from 'node:assert/strict'
import test from 'node:test'
import { createFixtureTransport, FIXTURE_VIEWS } from '../src/lib/explore-fixtures.js'
import {
  allowedImageUrl,
  allowedSourceImages,
  safeHttpsUrl,
  safeLinkUrl,
  sourceDate,
  sourceDomain,
  sourceProvider,
  sourceReceipt,
  sourceViaLabel,
} from '../src/lib/explore-sources.js'

test('source providers and the remote image allow-list follow Contract v3', () => {
  assert.equal(sourceProvider({ provider: 'exa', via: 'monid/exa/search' }), 'exa')
  assert.equal(sourceProvider({ via: 'monid/brave/news' }), 'brave')
  assert.equal(sourceViaLabel({ provider: 'exa' }), 'via Monid · exa')

  const image = 'https://thumb.wikimedia.org/wikipedia/commons/thumb/1/10/neuron.png/960px-neuron.png'
  const allowed = allowedSourceImages([
    { image },
    { image: 'http://example.com/not-https.png' },
    { image: 'not a url' },
  ])
  assert.equal(allowed.size, 1)
  assert.equal(allowedImageUrl(image, allowed), image)
  assert.equal(allowedImageUrl('https://example.com/other.png', allowed), null)
  assert.equal(allowedImageUrl('http://example.com/other.png', null), null)
  assert.equal(allowedImageUrl('https://example.com/page.png', null), 'https://example.com/page.png')
})

test('the dev fixture includes Contract v3 sources, a Card image and Monid statuses', async () => {
  const neuro = FIXTURE_VIEWS[0]
  assert.equal(neuro.sources.every((source) => source.provider && source.snippet), true)
  const imageSource = neuro.sources.find((source) => source.image)
  assert.ok(imageSource)
  assert.match(imageSource.image, /^https:\/\//)
  assert.match(neuro.source, /Cards\(\[/)
  assert.ok(neuro.source.includes(imageSource.image))

  const transport = createFixtureTransport({ tick: 1, statusTick: 1, visualTick: 1 })
  const statuses = []
  await transport.start(
    { topic: 'neuroscience' },
    (type, payload) => {
      if (type === 'status') statuses.push(payload.text)
    },
  )
  assert.ok(statuses.some((text) => text === 'Searching recent papers · Monid'))
  assert.ok(statuses.some((text) => text === 'Fetching an image · Monid'))
})

test('only explicit http(s) URLs are kept as Explore link targets', () => {
  assert.equal(safeLinkUrl('https://example.com/paper'), 'https://example.com/paper')
  assert.equal(safeLinkUrl('http://example.com/paper'), 'http://example.com/paper')
  assert.equal(safeLinkUrl(' https://example.com/a '), 'https://example.com/a')
  assert.equal(safeLinkUrl('javascript:alert(1)'), null)
  assert.equal(safeLinkUrl('data:text/html,<script>alert(1)</script>'), null)
  assert.equal(safeLinkUrl('/node/12'), null)
  assert.equal(safeLinkUrl('not a url'), null)
  assert.equal(safeLinkUrl(''), null)
})

test('source popover links are https only, with a domain and date for each row', () => {
  assert.equal(safeHttpsUrl('https://www.nature.com/articles/x'), 'https://www.nature.com/articles/x')
  assert.equal(safeHttpsUrl('http://www.nature.com/articles/x'), null)
  assert.equal(safeHttpsUrl('javascript:alert(1)'), null)
  assert.equal(sourceDomain('https://www.nature.com/articles/x'), 'nature.com')
  assert.equal(sourceDomain('not a url'), '')
  assert.equal(sourceDate({ date: '2024-03-12' }), '2024-03-12')
  assert.equal(sourceDate({ date: '2024-03-12T10:00:00Z' }), '2024-03-12')
  assert.equal(sourceDate({ published_at: '2017-02-01' }), '2017-02-01')
  assert.equal(sourceDate({}), '')
})

test('a source with a receipt shows its tool, time and cost on one line', () => {
  const receipt = { tool: 'exa /search', seconds: 2.54, cost: 0.004 }
  assert.equal(sourceReceipt({ receipt }), 'exa /search · 2.5 s · $0.004')
  assert.equal(sourceViaLabel({ provider: 'exa', receipt }), 'Monid · exa /search · 2.5 s · $0.004')
  assert.equal(sourceReceipt({ receipt: { tool: 'sft /free/x', seconds: 1, cost: 0 } }), 'sft /free/x · 1.0 s')
  assert.equal(sourceReceipt({ receipt: { seconds: 1 } }), '')
  assert.equal(sourceReceipt({ provider: 'exa' }), '')
  // Without a receipt the line is what it always was.
  assert.equal(sourceViaLabel({ provider: 'exa' }), 'via Monid · exa')
})
