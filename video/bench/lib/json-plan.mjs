import { buildLibrary } from './openui.mjs'

const stub = { render: () => null }
const libraryFor = (subject) => buildLibrary(new Proxy({}, { get: () => stub }), subject)

// Arm (b) hands the model a JSON schema derived from the same zod schemas the catalogue uses.
// The JSON shape mirrors the OpenUI components 1:1: a `type` discriminator plus the component's
// own props (in positional order). The schema is built from `library.toSpec().schema.$defs`, which
// is the zod schema serialised by the library itself, so the limits (maxLength etc.) are the same.
export function jsonSchema(subject) {
  const defs = libraryFor(subject).toSpec().schema.$defs
  const partTypes = Object.keys(defs).filter((n) => n !== 'Lesson' && n !== 'Scene')
  const partDefs = {}
  for (const name of partTypes) {
    const d = defs[name]
    partDefs[name] = {
      type: 'object',
      properties: { type: { const: name }, ...d.properties },
      required: ['type', ...(d.required ?? [])],
      additionalProperties: false,
      ...(d.description ? { description: d.description } : {}),
    }
  }
  return {
    $schema: 'https://json-schema.org/draft/2020-12/schema',
    type: 'object',
    properties: {
      title: defs.Lesson.properties.title,
      scenes: { type: 'array', items: { $ref: '#/$defs/Scene' } },
    },
    required: ['title', 'scenes'],
    additionalProperties: false,
    $defs: {
      Scene: {
        type: 'object',
        properties: {
          narration: defs.Scene.properties.narration,
          parts: { type: 'array', items: { anyOf: partTypes.map((n) => ({ $ref: `#/$defs/${n}` })) } },
        },
        required: ['narration', 'parts'],
        additionalProperties: false,
      },
      ...partDefs,
    },
  }
}

// Serialise a JS value as an OpenUI Lang expression (strings quoted, arrays/objects inlined).
function expr(value) {
  if (value === null || value === undefined) return 'null'
  if (typeof value === 'string') return JSON.stringify(value)
  if (typeof value === 'number' || typeof value === 'boolean') return String(value)
  if (Array.isArray(value)) return `[${value.map(expr).join(', ')}]`
  if (typeof value === 'object') return `{${Object.entries(value).map(([k, v]) => `${k}: ${expr(v)}`).join(', ')}}`
  return String(value)
}

// Convert the arm-(b) JSON to OpenUI source. Unknown keys and missing required props are errors,
// so the conversion is at least as strict about structure as arm (a)'s parser (additionalProperties:
// false, positional args). The result is fed to `validatePlan`, so the limits checks are identical.
export function jsonToOpenUI(json, subject) {
  const defs = libraryFor(subject).toSpec().schema.$defs
  if (!json || typeof json !== 'object' || Array.isArray(json)) throw new Error('the plan must be a JSON object')
  if (typeof json.title !== 'string') throw new Error('Lesson: missing "title" string')
  if (!Array.isArray(json.scenes)) throw new Error('Lesson: missing "scenes" array')

  const known = new Set(Object.keys(defs))
  const lines = []
  const sceneNames = json.scenes.map((_, i) => `scene${i + 1}`)
  lines.push(`root = Lesson(${expr(json.title)}, [${sceneNames.join(', ')}])`)

  json.scenes.forEach((scene, i) => {
    const name = sceneNames[i]
    if (!scene || typeof scene !== 'object' || Array.isArray(scene)) throw new Error(`Scene ${i + 1}: must be an object`)
    if (typeof scene.narration !== 'string') throw new Error(`Scene ${i + 1}: missing "narration" string`)
    if (!Array.isArray(scene.parts)) throw new Error(`Scene ${i + 1}: missing "parts" array`)
    const refs = scene.parts.map((part, j) => {
      if (!part || typeof part !== 'object' || Array.isArray(part)) throw new Error(`Scene ${i + 1} part ${j + 1}: must be an object`)
      const type = part.type
      const def = defs[type]
      if (!def || type === 'Lesson' || type === 'Scene') {
        throw new Error(`Scene ${i + 1} part ${j + 1}: unknown part type "${type}"`)
      }
      const keys = Object.keys(def.properties ?? {})
      for (const key of Object.keys(part)) {
        if (key === 'type') continue
        if (!keys.includes(key)) throw new Error(`${type}: unknown field "${key}"`)
      }
      const args = []
      for (const key of keys) {
        const required = (def.required ?? []).includes(key)
        const has = key in part && part[key] !== undefined && part[key] !== null
        if (!has) {
          if (required) throw new Error(`${type}: missing required "${key}"`)
          break // optional trailing args are omitted from the end
        }
        args.push(expr(part[key]))
      }
      const pname = `${name}_p${j + 1}`
      lines.push(`${pname} = ${type}(${args.join(', ')})`)
      return pname
    })
    lines.push(`${name} = Scene(${expr(scene.narration)}, [${refs.join(', ')}])`)
  })
  return lines.join('\n')
}

// The arm-(b) example is the same lesson as arm (a)'s example, written as JSON. Kept in sync by
// hand with `video/src/catalog/index.js` EXAMPLES; they are one-to-one equivalent.
export const JSON_EXAMPLES = {
  general: {
    title: 'Why we test',
    scenes: [
      { narration: 'Before shipping, we check that the code does what we expect.', parts: [{ type: 'Heading', text: 'Why we test' }] },
      {
        narration: 'A test fails early, when fixing it is cheap. It also documents the expected behaviour.',
        parts: [
          { type: 'Bullets', items: ['Fails early', 'Documents behaviour'] },
          { type: 'Callout', kind: 'tip', text: 'Write the test first.' },
        ],
      },
    ],
  },
  programming: {
    title: 'Transform an array with map',
    scenes: [
      { narration: 'The map method builds a new array by applying a function to every element.', parts: [{ type: 'Heading', text: 'Array.map' }] },
      {
        narration: 'Here each number is doubled. The original array does not change.',
        parts: [
          { type: 'Code', code: '[1, 2, 3].map(x => x * 2)', language: 'js' },
          { type: 'Transform', input: ['1', '2', '3'], operation: 'x => x * 2', output: ['2', '4', '6'] },
        ],
      },
    ],
  },
  maths: {
    title: 'Completing the square',
    scenes: [
      { narration: 'We rewrite a quadratic so that its minimum can be read at once.', parts: [{ type: 'Heading', text: 'Completing the square' }] },
      {
        narration: 'Half of the middle coefficient, squared, is added and subtracted. Then the first three terms form a perfect square.',
        parts: [
          { type: 'Equation', lines: ['x² + 6x + 5', 'x² + 6x + 9 − 9 + 5', '(x + 3)² − 4'] },
          { type: 'Plot', expression: '(x+3)^2-4', from: -7, to: 1, label: 'y = (x + 3)² − 4' },
        ],
      },
    ],
  },
}
