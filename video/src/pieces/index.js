// Engine-level pieces beyond the base ones: generic pieces any domain can use (a chart, a timeline, a
// comparison, a diagram). Each is one module with the same contract as a set's part, in src/pieces/<name>.js:
//
//   export default {
//     description,                       // for the model: what it is, its element ids, its limits
//     props: () => z.object({...}),      // few props, named for what the piece is
//     layout: (name, props, top, box) => ({ prims, height, width? }),
//     check: (props, where, add) => {},  // limits the schema cannot say
//     example: '...',                    // a complete small plan that uses it and validates (tests/registry.test.mjs)
//   }
//
// Motion is the engine's, by the classes a primitive carries: `grow` (a bar rises from its base), `draw`
// (the paths inside it are traced), `count` (its number counts up from zero), `zoom` (an image's <img>
// pans slowly, Ken Burns), plus the construction every piece gets (boxes rise and fade in order, text is
// written, lines are drawn), focus and identity. Register a piece by importing it here; a domain loads
// the ones it lists in its `pieces`.

import timeline from './timeline.js'
import diagram from './diagram.js'
import compare from './compare.js'
import chart from './chart.js'
import image from './image.js'

export const ENGINE_PIECES = { Chart: chart, Timeline: timeline, Compare: compare, Diagram: diagram, Image: image }
