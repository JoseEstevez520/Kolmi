# Set contract

A **set** adds pieces for one subject matter to a domain (`programming` and `maths` live in
`educational`). It is one module, `src/domains/<domain>/sets/<name>/index.js`, listed in that domain's
`sets/index.js`. Nothing in the engine changes: the library, the prompt, the validator and the stage all
read the registry (`src/domains/index.js`).

## The module

```js
import { z } from 'zod'
import { PIECES } from '../../../../engine/layout.js'   // reuse the base pieces inside yours

export default {
  name: 'chemistry',                    // equals the folder name
  summary: 'molecules and reactions',   // one line, shown in the prompt
  parts: {
    Molecule: {
      description: 'What it is and when to use it, written for a model. Say which element ids it has.',
      props: () => z.object({ formula: z.string(), atoms: z.array(z.string()) }),
      // Where the engine puts it: (name, props, top) -> { prims, height, width? }
      layout: (name, { formula, atoms }, y) => ({ prims: [/* see below */], height: 90 }),
      // Limits the schema cannot express: check(props, where, add); add(where, message) records a problem
      check: (props, where, add) => { if (props.atoms.length > 6) add(where, 'Molecule: at most 6 atoms') },
    },
  },
  example: 'a complete plan that uses every part and validates',
}
```

A **primitive** is `{ k, e, x, y, w, h, t, c }`: `k` a stable key (unique in the beat; use `${name}.<id>`), `e` the
element id a `mark` names (`"name.id"`), a box in the stage layer (1920x1080, the right column is x 1085, width 780,
from y 150), `t` the text (or `html`), and `c` classes: `box`, `pill`, `item`, `text`, `mono`, `center`, `small`,
`big`, `muted`, `out`. Marks add the states `hi solid ok bad off strike hide`. The engine animates a primitive between
beats from its key: same key moves and changes, a new key enters, a missing key leaves. You never write motion.

## What the registry does for you

- `buildLibrary` adds the parts to the subject's library (`<domain>/<set>`, or the set's bare name if unique), so the
  prompt lists them and the parser accepts them.
- `validate.js` runs your `check` and the layout (a beat that does not fit fails with how many pixels over).
- `tests/registry.test.mjs` checks every part has a description, a props schema, a `layout`, a `check`, that the
  example validates and uses every part. `npm test` must pass; then `npm run prompt`.

## Rules

- Few props, named for what the piece is. The model should need no coordinates, durations or effects.
- Element ids are part of the description: the model needs them to write `mark`.
- Shared numbers live in `src/catalog/limits.js`; a number specific to one part is a local constant.
- Use classes and theme tokens, never literal colours (a theme swap restyles everything).
- Do not touch `src/main.js` or `src/engine/stage.js` for a new piece: if the stage cannot draw what you need
  (a new kind of primitive), that is an engine change, made once for everyone.
