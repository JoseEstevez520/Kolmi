import { defineComponent, h } from 'vue'

// A scene's figure only gets its `step`. What it draws (the code, the names, the sentences) comes
// from the lesson's data: a `bt.data` node in the page's first block hands each figure its data,
// under the figure's name, before any scene is drawn.
const store = {}

export const BtData = defineComponent({
  name: 'BtData',
  props: { figures: { type: Object, default: () => ({}) } },
  setup(props) {
    Object.assign(store, props.figures)
    return () => null
  },
})

// A figure that reads its data from the store (the data of `source`, when another figure shares it),
// and gets `extra` as props.
export const withData = (name, Figure, extra = {}, source = name) =>
  defineComponent({
    name: `BtFigure(${name})`,
    props: { step: { type: Number, default: 0 } },
    setup: (props) => () => (store[source] ? h(Figure, { ...extra, step: props.step, data: store[source] }) : null),
  })
