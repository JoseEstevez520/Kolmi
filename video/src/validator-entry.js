// The validator as one script with no DOM and no Node APIs, so a host without Node (an API server,
// through MiniRacer) can run it. `videoKit.validate(source, subject)` returns the JSON string
// scripts/validate.mjs would print.
import { subjects } from './catalog/index.js'
import { validatePlan } from './validate.js'

export const validate = (source, subject) => JSON.stringify(validatePlan(source, subject))
export { subjects }
