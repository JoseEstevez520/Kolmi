import { h } from 'vue'
import { DiagramChip } from 'elastic-ui'
import { renderer } from '../core.js'

const list = (v) => (Array.isArray(v) ? v : [])

// An array's cells are the library's diagram chips in a row: the same tinted part the page
// catalogue draws a Figure with. The lit cell takes the accent tint, the others stay grey.
const cells = (items, mark) =>
  h(
    'div',
    { class: 'cells' },
    list(items).map((item, i) => h(DiagramChip, { key: i, class: 'cell', color: i === mark ? 'var(--color-accent)' : undefined }, () => String(item))),
  )

export const programmingRenderers = {
  Array: renderer(({ items, label, mark }) =>
    h('figure', { class: 'array' }, [label ? h('figcaption', { class: 'caption' }, label) : null, cells(items, mark)]),
  ),
  Transform: renderer(({ input, operation = '', output }) =>
    h('figure', { class: 'transform' }, [
      cells(input),
      h('div', { class: 'operation' }, [h('span', { class: 'arrow', 'aria-hidden': 'true' }, '↓'), h('code', null, operation)]),
      cells(output),
    ]),
  ),
}
