# The set contract

A **set** is a subject's own pieces, added beside the core parts. One set = one module under
`src/domains/<domain>/sets/<name>/`, listed in the registry `src/domains/<domain>/sets/index.js`. Everything else — the library,
the prompt, the renderers, the validator — derives from the registry, so a set that meets this
contract works end to end: the model can write it, the page can draw it, and the plan is checked.

## The shape

A set module (`src/domains/<domain>/sets/<name>/index.js`) exports one object:

```js
export default {
  name: 'subject',              // == the folder name and the registry key
  summary: 'what the set covers', // one line, shown in the prompt preamble
  parts: {
    PartName: {
      description: '…',         // written for the model that writes the plan
      props: () => z.object({ … }), // the zod schema the arguments must fit
      render: (props, renderNode) => VNode, // over elastic-ui
      check: (props, where, add) => { … },  // limits the schema cannot express
      example: '…',             // optional: one line, folded into the set's example
    },
  },
  example: `root = Video(…) …`, // a complete, small plan that validates
}
```

- `name` must equal the folder name and the key used in the registry. The prompt, the parser and
  the validator all key the subject by it.
- `parts` is the union a scene accepts *beside* the core parts. A scene may mix core and set
  parts; a set never changes the core.
- `example` is the whole plan shown in the subject's prompt, and the contract test validates it.
  It must use every part of the set at least once.

## The part fields

**`description`** — one or two sentences, written for a model. Say what the piece shows and its
limits in plain words, the way the core parts do (`src/catalog/core.js`).

**`props()`** — a function returning a zod object schema. This is both the parser's contract (what
arguments are accepted) and the prompt's signature (what the model is told). Keep the limits the
schema can express here (`z.string().max(n)`, `z.array(...).max(n)`, `z.number().int()`). A number
shared by several parts lives in `src/catalog/limits.js`:

```js
import { LIMITS as L } from '../../catalog/limits.js'
```

A number only this part uses (a formula's length, an atom count) is a local constant in the
module — do not crowd `limits.js` with a number nothing else shares.

**`render`** — `(props, renderNode) => VNode`, built with `h` from Vue and parts from elastic-ui.
`render/index.js` wraps it with the same `renderer` helper the core parts use, so it receives the
props object and a `renderNode` it may ignore. It must compose elastic-ui's parts and the
`src/style.css` classes (`caption`, `cells`, `operation` …); do not hand-build a stand-in for a
piece the library already has. If a piece is missing, say so — it goes into elastic-ui, not here.

**`check`** — `(props, where, add) => void`. The validator calls it as a fourth layer, after the
parser and the schema, for the limits the schema cannot express (a mark that must index a cell, a
label length, an expression that must parse). `add(where, message)` records one problem, and the
message must be written for the model that wrote the plan, so it can fix it on a retry. Use the
shared helpers, which prefix the part's name and match the core parts' wording:

```js
import { arrayOf, checks } from '../check.js'

check: (props, where, add) => {
  const { long, count } = checks('PartName', where, add)
  count(props.items, L.something, 'cells')          // "PartName: 9 cells; at most 8"
  arrayOf(props.items).forEach((x) => long(x, L.x, 'a cell')) // "PartName: a cell is … characters; keep it to …"
}
```

`checks(name, where, add)` returns `{ long, count, arrayOf }`: `long(value, max, what)` reports a
string over `max`; `count(list, max, what)` reports a list over `max`. Anything the schema can
already express does not belong in `check`.

**`example` (per part, optional)** — a one-line piece, folded into the set's example. The contract
does not require it; the set's top-level `example` is required.

## The registry

`src/domains/<domain>/sets/index.js` is the single list of sets. Add one import and one key; that is the only file
besides the new module that changes:

```js
import chemistry from './chemistry/index.js'

export const SETS = { programming, maths, chemistry }
export const SET_NAMES = Object.keys(SETS)
```

Nothing in `catalog/core.js`, `render/core.js` or `validate.js` changes when a set is added.

## What the contract guarantees

`tests/registry.test.mjs` checks, for every registered set, that each part has a description, a
`props()` returning a schema, a `render` and a `check`; that the subject's library builds and its
prompt generates; and that the set's example validates (`ok: true`) and mentions every part. A set
that passes this test works with `scripts/validate.mjs` and `scripts/prompt.mjs` unchanged.

## Worked example

`src/domains/educational/sets/chemistry/index.js` — two parts, both over elastic-ui's `DiagramChip` and the shared
layout classes, with checks for what the schema cannot express:

```js
import { z } from 'zod'
import { h } from 'vue'
import { DiagramChip } from 'elastic-ui'
import { LIMITS as L } from '../../catalog/limits.js'
import { arrayOf, checks } from '../check.js'

const cells = (items) =>
  h('div', { class: 'cells' }, arrayOf(items).map((item, i) => h(DiagramChip, { key: i, class: 'cell' }, () => String(item))))

const Molecule = {
  description: 'A chemical formula and the count of each atom in it, as a row of cells. Up to 6 atoms of 10 characters.',
  props: () =>
    z.object({
      formula: z.string().max(20),
      atoms: z.array(z.string().max(10)).max(6),
    }),
  render: ({ formula, atoms }) =>
    h('figure', { class: 'molecule' }, [h('figcaption', { class: 'caption' }, formula), cells(atoms)]),
  check: (props, where, add) => {
    const { long, count } = checks('Molecule', where, add)
    long(props.formula, 20, 'the formula')
    count(props.atoms, 6, 'atoms')
    arrayOf(props.atoms).forEach((a) => long(a, 10, 'an atom'))
  },
}

const Reaction = {
  description: 'Reactants turning into products: the two sides as rows of cells with an arrow between. Up to 4 cells a side.',
  props: () =>
    z.object({
      reactants: z.array(z.string().max(10)).max(4),
      products: z.array(z.string().max(10)).max(4),
    }),
  render: ({ reactants, products }) =>
    h('figure', { class: 'reaction' }, [
      cells(reactants),
      h('div', { class: 'operation' }, [h('span', { class: 'arrow', 'aria-hidden': 'true' }, '→')]),
      cells(products),
    ]),
  check: (props, where, add) => {
    const { long, count } = checks('Reaction', where, add)
    for (const key of ['reactants', 'products']) {
      count(props[key], 4, `${key}`)
      arrayOf(props[key]).forEach((x) => long(x, 10, `a ${key} cell`))
    }
  },
}

export default {
  name: 'chemistry',
  summary: 'molecules and reactions',
  parts: { Molecule, Reaction },
  example: `root = Video("Water is H2O", [intro, react])
intro = Scene("A water molecule has two hydrogen atoms and one oxygen atom.", [Heading("Water"), Molecule("H₂O", ["2 × H", "1 × O"])])
react = Scene("Hydrogen and oxygen react to make water.", [Reaction(["2 H₂", "O₂"], ["2 H₂O"])])`,
}
```

Then `src/domains/<domain>/sets/index.js` lists it, `npm test` checks the contract, and `npm run prompt:kolmi`
regenerates the prompts.
