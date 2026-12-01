import { defineComponent, h } from 'vue'
import { mcpUrl } from '../../../lib/mcp-clients.js'
import { longPrompt } from '../../../routes-content/spring-boot/longPrompt.js'
import LongExercise from '../LongExercise.vue'
import OrderExercise from '../OrderExercise.vue'
import RelateExercise from '../RelateExercise.vue'
import SortExercise from '../SortExercise.vue'
import { setFigures } from './data.js'
import { icon, withIcons } from './icons.js'

// The small nodes these lessons need that a page's data can name. The exercises that take icons
// get them by name here: the data says «shapes», the exercise gets the component.

// Carries what the scenes' figures draw (see data.js). It draws nothing itself.
export const Data = defineComponent({
  props: { figures: { type: Object, required: true } },
  setup(props) {
    setFigures(props.figures)
    return () => null
  },
})

// A brand logo over a heading: `small` is the practice pages' size.
export const Logo = (props) => h(icon(`logo-${props.name}`), { class: props.small ? 'mx-auto mb-5 !size-16' : 'mx-auto mb-6 !size-24' })

// The five names of an intro, each with its icon and colour, one after another.
export const Pieces = (props) =>
  h(
    'ul',
    { class: 'mt-6 flex flex-wrap justify-center gap-x-6 gap-y-3' },
    props.items.map((p, i) =>
      h('li', { key: p.name, class: ['rt-appear flex items-center gap-2 font-semibold', `rt-${p.color}`], style: { animationDelay: `${i * 0.12}s` } }, [
        h(icon(p.icon), { class: 'size-6 rt-ink', 'aria-hidden': 'true' }),
        p.name,
      ]),
    ),
  )

// The tile that closes a practice page: a coloured square, centred.
export const Tile = (props) => h('span', { class: `rt-tile rt-${props.color} rt-ink mx-auto` }, [h(icon(props.icon), { 'aria-hidden': 'true' })])

export const Relate = (props) => h(RelateExercise, { ...props, pairs: withIcons(props.pairs) })
export const Sort = (props) => h(SortExercise, { ...props, choices: withIcons(props.choices) })
export const Order = (props) => h(OrderExercise, { ...props, steps: withIcons(props.steps) })

// The long exercise: the page gives the statement and the topic; the prompt the person copies is
// built here, with where the MCP is.
export const Long = (props) =>
  h(LongExercise, { statement: props.statement, todos: props.todos, prompt: longPrompt({ topic: props.topic, exercise: props.exercise, mcpUrl: mcpUrl() }) })

