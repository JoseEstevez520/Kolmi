import { defineComponent, h } from 'vue'
import { icons } from './icons.js'

// The big round icon on a lesson's opening and closing blocks.
export const DdTile = defineComponent({
  name: 'DdTile',
  props: { icon: { type: String, required: true }, color: { type: String, default: 'amber' }, size: { type: String, default: '' } },
  setup: (p) => () => h('span', { class: `rt-tile rt-${p.color} rt-ink mx-auto` }, [h(icons[p.icon], { class: p.size, 'aria-hidden': 'true' })]),
})
