import { z } from 'zod'
import { LIMITS as L } from '../../../../catalog/limits.js'
import { PIECES } from '../../../../engine/layout.js'

// A content set, one module: what a part is (description, props), how the engine lays it out
// (`layout(name, props, top)` -> { prims, height }) and how it is checked. `example` is a complete plan
// that uses every part. The registry (../index.js) lists it; the engine does not change.

const Transform = {
  description: `An operation turning one array into another (map, filter, reduce): the input cells, the operation as code, the output cells. Element ids are "name.in.0", "name.out.0"... Up to ${L.cells} cells each.`,
  props: () =>
    z.object({
      input: z.array(z.string()),
      operation: z.string().describe('Such as "x => x * 2"'),
      output: z.array(z.string()),
    }),
  layout(name, { input = [], operation = '', output = [] }, y, B = { x: 1085, w: 780 }) {
    const a = PIECES.Cells(`${name}.in`, { items: input, index: false }, y, B)
    const opY = y + a.height + 14
    const op = [
      { k: `${name}.arrow`, e: `${name}.op`, x: B.x, y: opY, w: 90, h: 50, t: '↓', c: 'text mono center muted' },
      { k: `${name}.op`, e: `${name}.op`, x: B.x + 95, y: opY, w: B.w - 180, h: 50, t: operation, c: 'text mono muted' },
    ]
    const b = PIECES.Cells(`${name}.out`, { items: output, index: false }, opY + 64, B)
    return { prims: [...a.prims, ...op, ...b.prims], height: opY + 64 + b.height - y, width: Math.max(a.width, b.width) }
  },
  check(props, where, add) {
    for (const key of ['input', 'output']) {
      const items = props[key] ?? []
      if (items.length > L.cells) add(where, `Transform: ${items.length} ${key} cells; at most ${L.cells}`)
      items.forEach((x) => { if (String(x).length > L.cell) add(where, `Transform: an ${key} cell is ${String(x).length} characters; at most ${L.cell}`) })
    }
    if (String(props.operation ?? '').length > 34) add(where, 'Transform: the operation is longer than 34 characters')
  },
}

export default {
  name: 'programming',
  summary: 'code and data structures',
  parts: { Transform },
  example: `root = Video("map doubles every element", [s])
s = Screen("Array.map", [b1, b2], code)
code = Code(["const doubled = [1, 2, 3].map(x => x * 2);"])
change = Transform(["1", "2", "3"], "x => x * 2", ["2", "4", "6"])
b1 = Beat("map applies a function to every element of an array.", [change], [0], {"change.in.0": "hi", "change.in.1": "hi", "change.in.2": "hi"})
b2 = Beat("The result is a new array, and the original does not change.", [change], [0], {"change.out.0": "solid", "change.out.1": "solid", "change.out.2": "solid"})`,
}
