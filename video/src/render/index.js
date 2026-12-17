import { coreRenderers, renderer } from './core.js'
import { DOMAINS } from '../domains/index.js'

// A set's renderers come from its parts, wrapped the same way the core parts are, under the part's
// name. Nothing is listed by hand: the domain registry is the source.
const renderers = { ...coreRenderers }
for (const domain of Object.values(DOMAINS)) {
  for (const set of Object.values(domain.sets ?? {})) {
    for (const [name, part] of Object.entries(set.parts)) renderers[name] = renderer(part.render)
  }
}

export { renderers }
