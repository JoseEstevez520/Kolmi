// The backend's door to the real OpenUI parser: JSON {source, subject} on stdin, JSON on stdout
// ({ok, errors:[{where, message}], scenes, seconds, narrations:[...]}). Exit 0 whenever it could answer.
import { validatePlan } from '../src/validate.js'
import { createParser } from '@openuidev/lang-core'
import { ROOT, buildLibrary } from '../src/catalog/index.js'

let input = ''
for await (const chunk of process.stdin) input += chunk
const { source, subject = 'general' } = JSON.parse(input)
const result = validatePlan(source, subject)
// The narrations, in order, so the worker can speak them without a parser of its own.
const stub = { render: () => null }
const tree = createParser(buildLibrary(new Proxy({}, { get: () => stub }), subject).toJSONSchema(), ROOT).parse(source ?? '')
result.title = tree?.root?.props?.title ?? ''
result.narrations = (tree?.root?.props?.scenes ?? []).map((s) => String(s?.props?.narration ?? ''))
process.stdout.write(JSON.stringify(result))
