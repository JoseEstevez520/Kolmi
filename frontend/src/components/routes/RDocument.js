import { defineComponent, h } from 'vue'
import BlocksExercise from './BlocksExercise.vue'
import GapsExercise from './GapsExercise.vue'
import LongExercise from './LongExercise.vue'
import OrderExercise from './OrderExercise.vue'
import PredictExercise from './PredictExercise.vue'
import QuizExercise from './QuizExercise.vue'
import RBlock from './RBlock.vue'
import RNext from './RNext.vue'
import ROpenUI from './ROpenUI.vue'
import RPiece from './RPiece.vue'
import RScene from './RScene.vue'
import RTerminal from './RTerminal.vue'
import RText from './RText.vue'
import RelateExercise from './RelateExercise.vue'
import SortExercise from './SortExercise.vue'
import { routeIcon } from './icons.js'
import { mcpUrl } from '../../lib/mcp-clients.js'
import { longPrompt } from '../../routes-content/spring-boot/longPrompt.js'
import { JavaLogo } from './logos.js'

// Draws a lesson written as data. The document is a list of blocks; a block holds nodes (a
// heading, a text, a terminal, an exercise…) and a scene shows a named figure while it says its
// steps. Every piece is code of the app; every word, question and answer comes from the data.
// A lesson brings its own pieces: each file in pieces/ is one lesson's (or one family's), so adding a
// lesson never edits another's. It exports `figures` (name -> component, for a scene) and
// `components` (node type -> component, which gets the node's other fields as props).
const FIGURES = {}
const CUSTOM = {}
for (const mod of Object.values(import.meta.glob('./pieces/*.js', { eager: true }))) {
  Object.assign(FIGURES, mod.figures)
  Object.assign(CUSTOM, mod.components)
}
const LOGOS = { java: JavaLogo }
const EXERCISES = {
  quiz: QuizExercise,
  sort: SortExercise,
  relate: RelateExercise,
  order: OrderExercise,
  predict: PredictExercise,
  gaps: GapsExercise,
  blocks: BlocksExercise,
}
const align = (n) => (n.align === 'center' ? 'text-center' : '')
const text = (s) => h(RText, { text: s })

const NODES = {
  heading: (n) => h(`h${n.level || 2}`, { class: align(n) }, n.text),
  text: (n) => h('p', { class: [align(n), n.small ? '!text-base' : '', n.class] }, [text(n.text)]),
  logo: (n) => h(LOGOS[n.name], { class: 'mx-auto mb-6 !size-24' }),
  tile: (n) => h('span', { class: 'rt-tile' }, [h(routeIcon(n.icon), { class: `rt-${n.color || 'amber'} rt-ink !size-11`, 'aria-hidden': 'true' })]),
  center: (n) => h('div', { class: 'text-center' }, (n.children || []).map(node)),
  terminal: (n) => h(RTerminal, { lines: n.lines, rows: n.rows, class: 'mx-auto mt-5 max-w-xl' }),
  list: (n) => h('ul', { class: 'grid gap-3' }, n.items.map((i) => h('li', { class: 'text-lg leading-relaxed text-fg-secondary' }, [text(i)]))),
  parts: (n) =>
    h('div', { class: 'rt-window mx-auto mt-5 max-w-2xl p-4' }, [
      h('div', { class: 'mb-3 flex items-center gap-2 font-semibold' }, [n.logo ? h(LOGOS[n.logo], { class: 'size-7' }) : null, n.title]),
      h(
        'div',
        { class: 'grid gap-3 sm:grid-cols-3' },
        n.items.map((k, i) =>
          h('div', { key: i, class: ['rt-part rt-appear flex flex-col items-center gap-1.5 px-3 py-4 text-center', `rt-${k.color}`], style: { animationDelay: `${i * 0.18}s` } }, [
            h(routeIcon(k.icon), { class: 'size-7 rt-ink', 'aria-hidden': 'true' }),
            h('span', { class: 'font-semibold' }, [text(k.name)]),
            h('span', { class: 'text-label text-fg-secondary' }, [text(k.what)]),
          ]),
        ),
      ),
    ]),
  piece: (n) => h(RPiece, { piece: n.code, label: n.label, height: n.height }),
  // Theory or a visual written in the page catalogue (OpenUI Lang), as the course generator does.
  openui: (n) => h(ROpenUI, { source: n.source }),
  // A project the person's own agent sets up: the prompt names the exercise it gets over the MCP.
  long: (n) => h(LongExercise, { statement: n.statement, todos: n.todos, prompt: longPrompt({ topic: n.topic, exercise: n.exercise, mcpUrl: mcpUrl() }) }),
  next: () => h(RNext),
}

// The data names an icon; the exercises want the component.
const named = (list) => (list || []).map((x) => (typeof x.icon === 'string' ? { ...x, icon: routeIcon(x.icon) } : x))
const ICONED = { relate: 'pairs', sort: 'choices', order: 'steps' }

function node(n) {
  if (NODES[n.type]) return NODES[n.type](n)
  const known = EXERCISES[n.type] || CUSTOM[n.type]
  if (known) {
    const { type, ...props } = n
    if (ICONED[type] && EXERCISES[type]) props[ICONED[type]] = named(props[ICONED[type]])
    return h(known, props)
  }
  console.warn('Unknown node in a lesson:', n.type)
  return null
}

function block(b) {
  if (b.type === 'scene') {
    const Figure = FIGURES[b.figure]
    if (b.piece) return h(RScene, { key: b.id, id: b.id, title: b.title, says: b.says }, { default: ({ step }) => h(RPiece, { piece: b.piece, label: b.title, height: b.height, step }) })
    return h(RScene, { key: b.id, id: b.id, title: b.title, says: b.says }, { default: ({ step }) => (Figure ? h(Figure, b.data === undefined ? { step } : { step, data: b.data }) : null) })
  }
  return h(
    RBlock,
    { key: b.id, id: b.id, title: b.title, layout: b.layout, gate: b.gate, optional: b.optional === true, total: b.total, heading: b.heading, kind: b.kind, icon: routeIcon(b.icon), color: b.color },
    { default: () => (b.children || []).map(node) },
  )
}

export default defineComponent({
  name: 'RDocument',
  props: { blocks: { type: Array, required: true } },
  setup: (props) => () => props.blocks.map(block),
})
