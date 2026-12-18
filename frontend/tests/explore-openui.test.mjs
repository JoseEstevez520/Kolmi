import assert from 'node:assert/strict'
import test from 'node:test'
import { createSSRApp, h } from 'vue'
import { renderToString } from 'vue/server-renderer'
import { createServer } from 'vite'
import { Renderer } from '@openuidev/vue-lang'

const raw = '<img src=x onerror=alert(1)>'

// Every block that draws Markdown in the catalogue, with the raw HTML in each of them.
const source = [
  'root = Page([text, callout, steps, walkthrough, table, desc, accordion, chat])',
  `text = Text("${raw}")`,
  `callout = Callout("warning", "**Note** ${raw}")`,
  'steps = Steps([step])',
  `step = StepItem("One", "${raw}")`,
  'walkthrough = CodeWalkthrough([wstep])',
  `wstep = WalkthroughStep("Start", "${raw}", "const a = 1")`,
  `table = Table(["${raw}"], [["${raw}"]])`,
  `desc = DescriptionList([item])`,
  `item = DescriptionItem("${raw}", "${raw}")`,
  'accordion = Accordion([section])',
  `section = AccordionItem("More", "${raw}")`,
  'chat = Chat([ask])',
  `ask = ChatMessage("assistant", "${raw}")`,
].join('\n')

async function render(library, body, i18n = null) {
  const app = createSSRApp({ render: () => h(Renderer, { response: body, library }) })
  if (i18n) app.use(i18n)
  return renderToString(app)
}

test('Explore renders Markdown without raw HTML while pages keep passing it through', async () => {
  const server = await createServer({
    server: { middlewareMode: true },
    appType: 'custom',
    logLevel: 'error',
  })
  try {
    const [explore, page] = await Promise.all([
      server.ssrLoadModule('/src/lib/explore-openui.js'),
      server.ssrLoadModule('/src/lib/openui/library.js'),
    ])
    const exploreHtml = await render(explore.exploreLibrary, source)
    assert.doesNotMatch(exploreHtml, /<img[\s>]/i)
    assert.ok(exploreHtml.includes('&lt;img src=x onerror=alert(1)&gt;'))

    const pageHtml = await render(page.pageLibrary, source)
    assert.match(pageHtml, /<img src=x onerror=alert\(1\)>/)
  } finally {
    await server.close()
  }
})

const generated = [
  'root = Page([voices, narration])',
  'voices = Voices("What people said", [Said("Practice a little every day", "ann", "https://www.reddit.com/r/piano/comments/x/y/z/", "Reddit", 41), Said("<b>Metronome</b> first", "bo", "javascript:alert(1)")], "Reddit")',
  'narration = Narration("An aqueduct", "https://img.test/a.png", "https://audio.test/a.mp3", "Water ran downhill.", [{t: "Water", s: 0, e: 0.4}, {t: "ran", s: 0.4, e: 0.7}, {t: "downhill.", s: 0.7, e: 1.2}], "AI-generated")',
].join('\n')

test('the generated pieces draw in Explore, quote and link as given, and exist nowhere else', async () => {
  const server = await createServer({
    server: { middlewareMode: true },
    appType: 'custom',
    logLevel: 'error',
  })
  try {
    const [explore, page, catalog] = await Promise.all([
      server.ssrLoadModule('/src/lib/explore-openui.js'),
      server.ssrLoadModule('/src/lib/openui/library.js'),
      server.ssrLoadModule('/src/lib/openui/catalog.js'),
    ])
    const { createI18n } = await server.ssrLoadModule('vue-i18n')
    const en = (await server.ssrLoadModule('/src/locales/en.js')).default
    const i18n = createI18n({ legacy: false, locale: 'en', messages: { en } })
    const html = await render(explore.exploreLibrary, generated, i18n)
    assert.match(html, /Practice a little every day/)
    assert.match(html, /href="https:\/\/www\.reddit\.com\/r\/piano\/comments\/x\/y\/z\/"/)
    // A link that is not https is not a link, and a quote's markup shows as text.
    assert.doesNotMatch(html, /javascript:/)
    assert.doesNotMatch(html, /<b>Metronome/)
    assert.match(html, /<audio[^>]*src="https:\/\/audio\.test\/a\.mp3"/)
    assert.match(html, /AI-generated/)
    // With no allow-list provided (as here) any https picture is drawn; Explore's body provides
    // the view's own sources, so there only the picture the app added to them is.
    assert.match(html, /<img src="https:\/\/img\.test\/a\.png"/)

    const pageSpec = page.pageLibrary.toSpec()
    for (const name of catalog.EXPLORE_ONLY) assert.equal(pageSpec.components[name], undefined)
    assert.ok(explore.exploreLibrary.toSpec().components.Voices)
  } finally {
    await server.close()
  }
})
