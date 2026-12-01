import { defineComponent, h } from 'vue'
import { icons } from './icons.js'

// An icon or logo drawn on its own, as the opening and closing of a lesson do: `class` goes to the
// icon, and `wrap` (if any) is the classes of a span around it.
export const BtMark = defineComponent({
  name: 'BtMark',
  inheritAttrs: false,
  props: { icon: { type: String, required: true }, wrap: { type: String, default: '' } },
  setup: (props, { attrs }) => () => {
    const icon = h(icons[props.icon], { class: attrs.class, 'aria-hidden': 'true' })
    return props.wrap ? h('span', { class: props.wrap }, [icon]) : icon
  },
})
