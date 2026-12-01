import { defineComponent, h } from 'vue'
import OrderExercise from '../OrderExercise.vue'
import SortExercise from '../SortExercise.vue'
import { iconFor } from '../../../lib/openui/icons.js'
import { icons } from './icons.js'

// The exercises of the app take their icons as components; in a lesson's data they are names. Each of
// these turns the names into components and hands the rest on as it came.
const icon = (name) => (typeof name === 'string' ? icons[name] || iconFor(name) : name)
const withIcons = (list) => list.map((x) => ({ ...x, icon: icon(x.icon) }))
const wrap = (name, Exercise, change) => defineComponent({ name, inheritAttrs: false, setup: (_, { attrs }) => () => h(Exercise, change(attrs)) })

export const DdSort = wrap('DdSort', SortExercise, (a) => ({ ...a, choices: withIcons(a.choices) }))
export const DdOrder = wrap('DdOrder', OrderExercise, (a) => ({ ...a, steps: withIcons(a.steps) }))
