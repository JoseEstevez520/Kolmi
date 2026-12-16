import assert from 'node:assert/strict'
import test from 'node:test'
import { createFixtureTransport, FIXTURE_VIEWS } from '../src/lib/explore-fixtures.js'
import {
  allowedImageUrl,
  allowedSourceImages,
  sourceProvider,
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
