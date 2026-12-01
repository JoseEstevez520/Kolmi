import { h } from 'vue'
import RCode from '../RCode.vue'
import RelateExercise from '../RelateExercise.vue'
import SortExercise from '../SortExercise.vue'
import LongExercise from '../LongExercise.vue'
import { lookup as routeIcon } from './icons.js'
import { mcpUrl } from '../../../lib/mcp-clients.js'
import { longPrompt } from '../../../routes-content/spring-boot/longPrompt.js'

// The exercises take icon components; the data names them. These wrappers look the names up, and
// give the lesson a code box and the long exercise without the lesson's words living in the app.
const withIcon = (list) => list.map((x) => ({ ...x, icon: routeIcon(x.icon) }))

export const Relate = { name: 'McRelate', props: { pairs: Array }, setup: (p) => () => h(RelateExercise, { pairs: withIcon(p.pairs) }) }
export const Sort = { name: 'McSort', props: { items: Array, choices: Array }, setup: (p) => () => h(SortExercise, { items: p.items, choices: withIcon(p.choices) }) }
export const Code = {
  name: 'McCode',
  props: { code: String, highlight: String, title: String },
  setup: (p) => () => h(RCode, { code: p.code, highlight: p.highlight, title: p.title }),
}
export const Long = {
  name: 'McLong',
  props: { statement: String, todos: Array, topic: String, exercise: String },
  setup: (p) => () => h(LongExercise, { statement: p.statement, todos: p.todos, prompt: longPrompt({ topic: p.topic, exercise: p.exercise, mcpUrl: mcpUrl() }) }),
}

// The big round icon on a lesson's opening and closing blocks.
export const Tile = {
  name: 'McTile',
  props: { icon: String, color: { type: String, default: 'amber' }, size: { type: String, default: '' } },
  setup: (p) => () => h('span', { class: `rt-tile rt-${p.color} rt-ink mx-auto` }, [h(routeIcon(p.icon), { class: p.size, 'aria-hidden': 'true' })]),
}
