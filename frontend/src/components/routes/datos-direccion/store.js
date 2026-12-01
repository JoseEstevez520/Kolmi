import { defineComponent, h } from 'vue'

// A scene's figure only gets its `step`. What it draws (the code, the addresses, the sentences) comes
// from the lesson's data: a `dd.data` node in the page's first block hands each figure its data, under
// the figure's name, before any scene is drawn.
const store = {}

export const DdData = defineComponent({
  name: 'DdData',
  props: { figures: { type: Object, default: () => ({}) } },
  setup(props) {
    Object.assign(store, props.figures)
    return () => null
  },
})

// A figure that reads its data from the store, and gets `extra` as props.
export const withData = (name, Figure, extra = {}) =>
  defineComponent({
    name: `DdFigure(${name})`,
    props: { step: { type: Number, default: 0 } },
    setup: (props) => () => (store[name] ? h(Figure, { ...extra, step: props.step, data: store[name] }) : null),
  })
