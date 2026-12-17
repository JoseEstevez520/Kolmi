// Copy this to src/domains/<domain>/sets/<name>/index.js and fill in the placeholders. A set is one module:
// its parts' descriptions, schemas, renderers and checks, plus a complete example plan. The
// contract is in docs/set-contract.md; build parts from elastic-ui and the src/style.css classes.
import { z } from 'zod'
import { h } from 'vue'
import { DiagramChip } from 'elastic-ui' // swap for the elastic-ui part(s) you actually use
import { LIMITS as L } from '../../catalog/limits.js'
import { arrayOf, checks } from '../check.js'

const PartName = {
  description: 'One or two sentences for the model that writes the plan: what this piece shows and its limits.',
  props: () =>
    z.object({
      // The arguments the model writes. Keep limits the schema can express here. Shared numbers
      // come from LIMITS (L.*); a number only this part uses is a local constant.
      items: z.array(z.string().max(L.arrayItem)).max(L.arrayItems),
      label: z.string().max(L.label).optional().describe('What it is'),
    }),
  render: ({ items, label }) =>
    // Over elastic-ui, with the existing layout classes: caption, cells, operation, arrow.
    h('figure', { class: 'array' }, [label ? h('figcaption', { class: 'caption' }, label) : null]),
  check: (props, where, add) => {
    // Limits the schema cannot express, written for the model that wrote the plan.
    const { long, count } = checks('PartName', where, add)
    count(props.items, L.arrayItems, 'cells')
    arrayOf(props.items).forEach((x) => long(x, L.arrayItem, 'a cell'))
    long(props.label, L.label, 'the label')
  },
}

export default {
  name: 'subject', // == the folder name and the registry key
  summary: 'what the subject covers', // one line, shown in the prompt preamble
  parts: { PartName },
  example: `root = Video("T", [s])
s = Scene("Narration in plain spoken sentences.", [Heading("Idea"), PartName(["a"])])`,
}
