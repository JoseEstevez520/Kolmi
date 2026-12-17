import { z } from 'zod'
import { h } from 'vue'
import { DiagramChip } from 'elastic-ui'
import { LIMITS as L } from '../../../../catalog/limits.js'
import { arrayOf, checks } from '../../../../check.js'

// A subject's set: pieces added beside the core. A set is data (name, summary, its parts) plus
// the parts' renderers and checks, all in one place. The registry (../index.js) lists it;
// catalog/index.js and render/index.js derive from the registry, and validate.js calls each
// part's check. Nothing in core.js changes when a set is added.
//
// A part is { description, props, render, check, example? }:
//   description  shown to the model in the prompt
//   props()      the zod schema the model's arguments must fit
//   render       (props, renderNode) => VNode, over elastic-ui (wrapped by render/index.js)
//   check        (props, where, add) => void, the limits the schema can't express
//   example      optional one-line piece, folded into the set's example

// An array's cells are the library's diagram chips in a row: the same tinted part the page
// catalogue draws a Figure with. The lit cell takes the accent tint, the others stay grey.
const cells = (items, mark) =>
  h(
    'div',
    { class: 'cells' },
    arrayOf(items).map((item, i) =>
      h(DiagramChip, { key: i, class: 'cell', color: i === mark ? 'var(--color-accent)' : undefined }, () => String(item)),
    ),
  )

const Array = {
  description: `A row of values, as cells: an array, a list, a tuple. The cell at \`mark\` (0-based) is lit. Up to ${L.arrayItems} cells of ${L.arrayItem} characters.`,
  props: () =>
    z.object({
      items: z.array(z.string().max(L.arrayItem)),
      label: z.string().max(L.label).optional().describe('What it is, such as "numbers"'),
      mark: z.number().int().optional().describe('Index of the cell to light'),
    }),
  render: ({ items, label, mark }) =>
    h('figure', { class: 'array' }, [label ? h('figcaption', { class: 'caption' }, label) : null, cells(items, mark)]),
  check: (props, where, add) => {
    const { long, count } = checks('Array', where, add)
    count(props.items, L.arrayItems, 'cells')
    arrayOf(props.items).forEach((x) => long(x, L.arrayItem, 'a cell'))
    long(props.label, L.label, 'the label')
    if (props.mark != null && !(Number.isInteger(props.mark) && props.mark >= 0 && props.mark < arrayOf(props.items).length)) {
      add(where, `Array: mark ${props.mark} is not a cell index (0 to ${arrayOf(props.items).length - 1})`)
    }
  },
}

const Transform = {
  description: `An operation turning one array into another (map, filter, reduce): the input cells, the operation written as code, the output cells. Up to ${L.arrayItems} cells each.`,
  props: () =>
    z.object({
      input: z.array(z.string().max(L.arrayItem)),
      operation: z.string().max(L.label).describe('Such as "x => x * 2"'),
      output: z.array(z.string().max(L.arrayItem)),
    }),
  render: ({ input, operation = '', output }) =>
    h('figure', { class: 'transform' }, [
      cells(input),
      h('div', { class: 'operation' }, [h('span', { class: 'arrow', 'aria-hidden': 'true' }, '↓'), h('code', null, operation)]),
      cells(output),
    ]),
  check: (props, where, add) => {
    const { long, count } = checks('Transform', where, add)
    for (const key of ['input', 'output']) {
      count(props[key], L.arrayItems, `${key} cells`)
      arrayOf(props[key]).forEach((x) => long(x, L.arrayItem, `an ${key} cell`))
    }
    long(props.operation, L.label, 'the operation')
  },
}

export default {
  name: 'programming',
  summary: 'code and data structures',
  parts: { Array, Transform },
  example: `root = Video("Transform an array with map", [intro, demo])
intro = Scene("The map method builds a new array by applying a function to every element.", [Heading("Array.map")])
demo = Scene("Here each number is doubled. The original array does not change.", [Code("[1, 2, 3].map(x => x * 2)", "js"), Transform(["1", "2", "3"], "x => x * 2", ["2", "4", "6"])])`,
}
