import { createParser } from '@openuidev/lang-core'
import { ROOT, buildLibrary, promptOptions } from './openui.mjs'
import { toVideo } from '../../src/engine/model.js'

// Arm (b) hands the model the same plan as JSON. The shape mirrors the OpenUI program one to one:
// `pieces` is an object whose keys are the piece names (their identity between beats), `screens`
// hold beats that list piece names in `show`. The piece schemas come from the library's own
// serialised zod schemas, so the limits are the same ones the OpenUI arm is told.
const libraryFor = (subject) => buildLibrary({}, subject)
const STRUCTURE = new Set(['Video', 'Screen', 'Beat', 'Code'])

export function jsonSchema(subject) {
  const defs = libraryFor(subject).toSpec().schema.$defs
  const pieceDefs = Object.fromEntries(
    Object.entries(defs)
      .filter(([n]) => !STRUCTURE.has(n))
      .map(([n, d]) => [
        n,
        { type: 'object', properties: { type: { const: n }, ...d.properties }, required: ['type', ...(d.required ?? [])], additionalProperties: false, ...(d.description ? { description: d.description } : {}) },
      ]),
  )
  const beat = defs.Beat.properties
  return {
    $schema: 'https://json-schema.org/draft/2020-12/schema',
    type: 'object',
    properties: {
      title: defs.Video.properties.title,
      pieces: { type: 'object', description: 'Every piece, by name. A name keeps a piece\'s identity between beats.', additionalProperties: { anyOf: Object.keys(pieceDefs).map((n) => ({ $ref: `#/$defs/${n}` })) } },
      screens: {
        type: 'array',
        items: {
          type: 'object',
          properties: {
            title: defs.Screen.properties.title,
            code: { type: 'array', items: { type: 'string' }, description: defs.Code.description },
            beats: { type: 'array', items: { type: 'object', properties: { say: beat.say, show: { type: 'array', items: { type: 'string' }, description: 'Names of pieces in `pieces`' }, hl: beat.hl, mark: beat.mark }, required: ['say'], additionalProperties: false, description: defs.Beat.description } },
          },
          required: ['title', 'beats'],
          additionalProperties: false,
          description: defs.Screen.description,
        },
      },
    },
    required: ['title', 'screens'],
    additionalProperties: false,
    $defs: pieceDefs,
  }
}

function expr(value) {
  if (value === null || value === undefined) return 'null'
  if (typeof value === 'string') return JSON.stringify(value)
  if (typeof value === 'number' || typeof value === 'boolean') return String(value)
  if (Array.isArray(value)) return `[${value.map(expr).join(', ')}]`
  if (typeof value === 'object') return `{${Object.entries(value).map(([k, v]) => `${JSON.stringify(k)}: ${expr(v)}`).join(', ')}}`
  return String(value)
}

const isObj = (v) => v && typeof v === 'object' && !Array.isArray(v)

/** The JSON plan as OpenUI source, so arm (b) is judged by exactly the same `validatePlan`. */
export function jsonToOpenUI(json, subject) {
  const defs = libraryFor(subject).toSpec().schema.$defs
  if (!isObj(json)) throw new Error('the plan must be a JSON object')
  if (typeof json.title !== 'string') throw new Error('missing "title" string')
  if (!Array.isArray(json.screens)) throw new Error('missing "screens" array')
  const pieces = json.pieces ?? {}
  if (!isObj(pieces)) throw new Error('"pieces" must be an object of named pieces')
  const lines = []
  const screenNames = json.screens.map((_, i) => `s${i + 1}`)
  lines.push(`root = Video(${expr(json.title)}, [${screenNames.join(', ')}])`)
  for (const [name, piece] of Object.entries(pieces)) {
    if (!isObj(piece)) throw new Error(`piece "${name}" must be an object`)
    const def = defs[piece.type]
    if (!def || STRUCTURE.has(piece.type)) throw new Error(`piece "${name}": unknown type "${piece.type}"`)
    const keys = Object.keys(def.properties ?? {})
    for (const key of Object.keys(piece)) if (key !== 'type' && !keys.includes(key)) throw new Error(`${piece.type} "${name}": unknown field "${key}"`)
    const args = []
    for (const key of keys) {
      const required = (def.required ?? []).includes(key)
      if (!(key in piece) || piece[key] == null) {
        if (required) throw new Error(`${piece.type} "${name}": missing required "${key}"`)
        break
      }
      args.push(expr(piece[key]))
    }
    lines.push(`${name} = ${piece.type}(${args.join(', ')})`)
  }
  let beatNo = 0
  json.screens.forEach((screen, i) => {
    if (!isObj(screen) || !Array.isArray(screen.beats)) throw new Error(`screen ${i + 1}: needs "title" and a "beats" array`)
    const refs = screen.beats.map((b) => {
      beatNo += 1
      if (!isObj(b) || typeof b.say !== 'string') throw new Error(`beat ${beatNo}: needs a "say" string`)
      for (const n of b.show ?? []) if (!(n in pieces)) throw new Error(`beat ${beatNo}: shows "${n}", which is not in "pieces"`)
      const args = [expr(b.say), `[${(b.show ?? []).join(', ')}]`]
      if (b.hl != null || b.mark) args.push(b.hl == null ? '[]' : expr(b.hl))
      if (b.mark) args.push(expr(b.mark))
      lines.push(`b${beatNo} = Beat(${args.join(', ')})`)
      return `b${beatNo}`
    })
    const code = Array.isArray(screen.code) ? `, c${i + 1}` : ''
    if (code) lines.push(`c${i + 1} = Code(${expr(screen.code)})`)
    lines.push(`${screenNames[i]} = Screen(${expr(screen.title ?? '')}, [${refs.join(', ')}]${code})`)
  })
  return lines.join('\n')
}

/** The OpenUI example as JSON, derived by parsing it: the two examples cannot drift apart. */
export function videoToJson(source, subject) {
  const parsed = createParser(libraryFor(subject).toJSONSchema(), ROOT).parse(source)
  const video = toVideo(parsed.root)
  const pieces = {}
  const screens = video.screens.map((s) => ({
    title: s.title,
    ...(s.code ? { code: s.code } : {}),
    beats: s.beats.map((b) => {
      for (const p of b.show) pieces[p.name] = { type: p.kind, ...p.props }
      return { say: b.say, show: b.show.map((p) => p.name), ...(b.hl.length ? { hl: b.hl.length === 1 ? b.hl[0] : b.hl } : {}), ...(Object.keys(b.mark).length ? { mark: b.mark } : {}) }
    }),
  }))
  return { title: video.title, pieces, screens }
}

export const exampleJson = (subject) => videoToJson(promptOptions(subject).examples[0], subject)
