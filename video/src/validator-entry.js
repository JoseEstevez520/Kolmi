// The validator as one script with no DOM and no Node APIs, so a host without Node (Kolmi's API,
// through MiniRacer) can run it. `kolmiVideo.validate(source, subject)` returns the JSON string
// scripts/validate.mjs would print; `kolmiVideo.narrations` is read from the same parse.
import { createParser } from '@openuidev/lang-core'
import { ROOT, SUBJECTS, buildLibrary } from './catalog/index.js'
import { validatePlan } from './validate.js'

const stub = { render: () => null }

export function validate(source, subject) {
  const result = validatePlan(source, subject)
  const tree = createParser(buildLibrary(new Proxy({}, { get: () => stub }), subject).toJSONSchema(), ROOT).parse(source ?? '')
  result.title = tree?.root?.props?.title ?? ''
  result.narrations = (tree?.root?.props?.scenes ?? []).map((s) => String(s?.props?.narration ?? ''))
  return JSON.stringify(result)
}

export const subjects = SUBJECTS
