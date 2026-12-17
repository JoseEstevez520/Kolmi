// The backend's door to the real OpenUI parser: JSON {source, subject} on stdin, JSON on stdout
// ({ok, errors:[{where, message}], beats, seconds, title, says:[...]}). Exit 0 whenever it could answer.
import { validatePlan } from '../src/validate.js'

let input = ''
for await (const chunk of process.stdin) input += chunk
const { source, subject = 'general' } = JSON.parse(input)
process.stdout.write(JSON.stringify(validatePlan(source, subject)))
