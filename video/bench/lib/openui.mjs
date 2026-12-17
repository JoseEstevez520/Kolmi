// The single place the bench touches Kolmi's video catalogue. Arms (a) and (b) validate
// through the real OpenUI parser and the same zod-derived schemas the renderer uses, so their
// correctness criteria are identical. This is the only "Kolmi import" in the bench: the rest is
// self-contained (the AGENTS.md "no Kolmi imports" rule is read as "no backend/frontend app
// code", and the task explicitly requires validating arm (a) with `validatePlan`).
export { validatePlan } from '../../src/validate.js'
export { buildLibrary, LIMITS, ROOT, promptOptions, subjects } from '../../src/catalog/index.js'
