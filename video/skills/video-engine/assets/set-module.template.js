// Copy this to src/domains/<domain>/sets/<name>/index.js and fill in the placeholders. A set is one module:
// its pieces' descriptions, schemas, layouts and checks, plus a complete example plan. The contract is in
// docs/set-contract.md. A piece does not draw: `layout` returns primitives and the engine draws and animates them.
import { z } from 'zod'
import { LIMITS as L } from '../../../../catalog/limits.js'
import { arrayOf, checks } from '../../../../check.js'

const PartName = {
  description: 'One or two sentences for the model that writes the plan: what this piece shows, its element ids ("name.<id>") and its limits.',
  props: () =>
    z.object({
      // The arguments the model writes. Keep limits the schema can express here. Shared numbers
      // come from LIMITS (L.*); a number only this piece uses is a local constant.
      items: z.array(z.string()),
      label: z.string().optional().describe('What it is'),
    }),
  // (name, props, top, box) -> { prims, height }. A primitive: { k: stable key, e: element id a mark names,
  // x, y, w, h: its box (stage 1920x1080; the box gives x and w), t: text, c: classes (box pill item text mono center small big muted) }.
  layout: (name, { items = [] }, y, B = { x: 1085, w: 780 }) => ({
    prims: items.map((t, i) => ({ k: `${name}.${i}`, e: `${name}.${i}`, x: B.x, y: y + i * 76, w: B.w, h: 62, t, c: 'item' })),
    height: Math.max(0, items.length * 76 - 14),
  }),
  check: (props, where, add) => {
    // Limits the schema cannot express, written for the model that wrote the plan.
    const { long, count } = checks('PartName', where, add)
    count(props.items, 6, 'items')
    arrayOf(props.items).forEach((x) => long(x, 28, 'an item'))
    long(props.label, L.label, 'the label')
  },
}

export default {
  name: 'subject', // == the folder name and the registry key
  summary: 'what the subject covers', // one line, shown in the prompt preamble
  parts: { PartName },
  example: `root = Video("T", [s])
s = Screen("Idea", [b1, b2])
things = PartName(["one", "two"])
b1 = Beat("Here are two things.", [things])
b2 = Beat("The second one matters most.", [things], [], {"things.1": "solid"})`,
}
