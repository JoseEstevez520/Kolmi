import { coreRenderers } from './core.js'
import { mathsRenderers } from './sets/maths.js'
import { programmingRenderers } from './sets/programming.js'

// A subject's renderers register here by the names its set declares in catalog/sets.js.
export const renderers = { ...coreRenderers, ...programmingRenderers, ...mathsRenderers }
