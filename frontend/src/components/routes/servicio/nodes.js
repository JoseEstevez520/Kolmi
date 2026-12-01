import { h } from 'vue'
import OrderExercise from '../OrderExercise.vue'
import SortExercise from '../SortExercise.vue'
import { lookup } from './icons.js'

// The exercises take icon components; the data names them. These wrappers look the names up.
const withIcon = (list) => list.map((x) => ({ ...x, icon: lookup(x.icon) }))

export const Sort = { name: 'SvSort', props: { items: Array, choices: Array }, setup: (p) => () => h(SortExercise, { items: p.items, choices: withIcon(p.choices) }) }
export const Order = { name: 'SvOrder', props: { steps: Array, explanation: String }, setup: (p) => () => h(OrderExercise, { steps: withIcon(p.steps), explanation: p.explanation }) }
// The big round icon on a lesson's opening and closing blocks.
export const Tile = {
  name: 'SvTile',
  props: { icon: String, color: { type: String, default: 'amber' }, size: { type: String, default: '' } },
  setup: (p) => () => h('span', { class: `rt-tile rt-${p.color} rt-ink mx-auto` }, [h(lookup(p.icon), { class: p.size, 'aria-hidden': 'true' })]),
}
