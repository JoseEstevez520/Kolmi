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

async function render(library, body) {
  const app = createSSRApp({ render: () => h(Renderer, { response: body, library }) })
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
