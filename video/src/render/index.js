import { coreRenderers, renderer } from './core.js'
import { SETS } from '../sets/index.js'

// A subject's renderers come from its set's parts, wrapped the same way the core parts are,
// under the part's name. Nothing is listed by hand: the registry (sets/index.js) is the source.
const renderers = { ...coreRenderers }
for (const set of Object.values(SETS)) {
  for (const [name, part] of Object.entries(set.parts)) renderers[name] = renderer(part.render)
}

export { renderers }
