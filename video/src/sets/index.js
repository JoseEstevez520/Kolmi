// The subject sets, one module each under src/sets/<name>/. This registry is the single list of
// them: catalog/index.js (buildLibrary, promptOptions), render/index.js and validate.js all derive
// from it. Adding a subject means writing one module and listing it here — core.js and everything
// else stay untouched.

import programming from './programming/index.js'
import maths from './maths/index.js'

export const SETS = { programming, maths }
export const SET_NAMES = Object.keys(SETS)
