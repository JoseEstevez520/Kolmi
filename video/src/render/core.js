import { h } from 'vue'
import { Callout, CodeBlock, Prose, Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from 'elastic-ui'

// The base parts drawn with elastic-ui, each a thin pass-through of its props (design.md). The
// `part` wrapper is what the timeline reveals: one per part, in the order the narration reaches it.
const declared = ['props', 'renderNode']
export const renderer = (render) => ({
  props: declared,
  setup: (p) => () => render(p.props ?? {}, p.renderNode),
})
const list = (v) => (Array.isArray(v) ? v : [])

export const coreRenderers = {
  Lesson: renderer(({ scenes }, renderNode) => h('div', { class: 'lesson' }, renderNode(list(scenes)))),

  // A scene is a frame; its parts are revealed one by one by the timeline (timeline.js).
  Scene: renderer(({ parts }, renderNode) => {
    const nodes = list(parts)
    return h(
      'section',
      { class: 'scene', 'data-scene': '' },
      nodes.map((node) => h('div', { class: 'part', 'data-part': '' }, renderNode([node]))),
    )
  }),

  Heading: renderer(({ text = '' }) => h('h1', { class: 'video-heading' }, text)),

  Bullets: renderer(({ items }) =>
    h('ul', { class: 'video-bullets' }, list(items).map((item) => h('li', null, String(item)))),
  ),

  Callout: renderer(({ kind = 'note', text = '' }) =>
    h(Callout, { type: kind === 'tip' || kind === 'warning' ? kind : 'note' }, () => text),
  ),

  Code: renderer(({ code = '', language }) => h(CodeBlock, { code, language, wrap: true, class: 'video-code' })),

  Table: renderer(({ headers, rows }) =>
    h(Table, { class: 'video-table' }, () => [
      h(TableHeader, null, () => h(TableRow, null, () => list(headers).map((c) => h(TableHead, null, () => String(c))))),
      h(TableBody, null, () =>
        list(rows).map((row) => h(TableRow, null, () => list(row).map((c) => h(TableCell, null, () => String(c))))),
      ),
    ]),
  ),
}

export { Prose }
