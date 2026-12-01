import { defineComponent, h, markRaw } from 'vue'
import { Check, Cookie, Flag, Layers, Users } from '@lucide/vue'

// The big round icon on the lesson's opening and closing blocks.
const icons = { layers: markRaw(Layers), users: markRaw(Users), cookie: markRaw(Cookie), check: markRaw(Check), flag: markRaw(Flag) }

export const ScTile = defineComponent({
  name: 'ScTile',
  props: { icon: { type: String, required: true }, color: { type: String, default: 'violet' }, size: { type: String, default: '' } },
  setup: (p) => () => h('span', { class: `rt-tile rt-${p.color} rt-ink mx-auto` }, [h(icons[p.icon], { class: p.size, 'aria-hidden': 'true' })]),
})
