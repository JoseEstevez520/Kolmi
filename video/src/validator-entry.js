// The validator as one script with no DOM and no Node APIs, so a host without Node (an API server,
// through MiniRacer) can run it. `videoKit.validate(source, subject, ctxJson)` returns the JSON string
// scripts/validate.mjs would print; `ctxJson` is an optional JSON string such as `{"images": [...]}`,
// the list of image ids the plan may use.
import { subjects } from './catalog/index.js'
import { validatePlan } from './validate.js'

export const validate = (source, subject, ctxJson) => JSON.stringify(validatePlan(source, subject, ctxJson ? JSON.parse(ctxJson) : undefined))
export { subjects }
