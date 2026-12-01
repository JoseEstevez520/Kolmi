import { defineComponent, h, markRaw } from 'vue'
import OrderExercise from '../OrderExercise.vue'
import PredictExercise from '../PredictExercise.vue'
import RelateExercise from '../RelateExercise.vue'
import SortExercise from '../SortExercise.vue'
import { icons } from './icons.js'
import ContextCard from './ContextCard.vue'

// The exercises of the app take their icons and figures as components. In a lesson's data they are
// names, so each of these turns the names into components and hands the rest on as it came.
const FIGURES = { 'bt.card': markRaw(ContextCard) }
const icon = (name) => (typeof name === 'string' ? icons[name] : name)
const withIcons = (list) => list.map((x) => ({ ...x, icon: icon(x.icon) }))

const wrap = (name, Exercise, change) =>
  defineComponent({ name, inheritAttrs: false, setup: (_, { attrs }) => () => h(Exercise, change(attrs)) })

export const BtRelate = wrap('BtRelate', RelateExercise, (a) => ({ ...a, pairs: withIcons(a.pairs) }))
export const BtSort = wrap('BtSort', SortExercise, (a) => ({ ...a, choices: withIcons(a.choices) }))
export const BtOrder = wrap('BtOrder', OrderExercise, (a) => ({ ...a, steps: withIcons(a.steps) }))
export const BtPredict = wrap('BtPredict', PredictExercise, (a) => ({
  ...a,
  rounds: a.rounds.map((r) => (r.figure ? { ...r, figure: FIGURES[r.figure] } : r)),
}))
