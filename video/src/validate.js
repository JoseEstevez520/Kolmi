import { createParser } from '@openuidev/lang-core'
import { LIMITS as L, ROOT, buildLibrary } from './catalog/index.js'
import { parseExpression } from './render/sets/expression.js'

// The plan check that stands before any voice or render is paid for. Three layers, each with
// messages written for the model that wrote the plan, so it can fix them on a retry:
//   1. OpenUI's own parser: syntax, unknown parts, missing or extra arguments, wrong types.
//   2. The limits the schema cannot express (lengths, counts, lines of code, cells).
//   3. The subject's checks (a Plot's expression must be one the renderer can draw).
// A fourth, the real layout, runs in the browser (overflow.js) once the plan is drawn.
const stub = { render: () => null }
const parsers = new Map()

function parserFor(subject) {
  if (!parsers.has(subject)) {
    const library = buildLibrary(new Proxy({}, { get: () => stub }), subject)
    parsers.set(subject, createParser(library.toJSONSchema(), ROOT))
  }
  return parsers.get(subject)
}

const arrayOf = (v) => (Array.isArray(v) ? v : [])
const nodes = (v) => arrayOf(v).filter((n) => n && typeof n === 'object' && n.typeName)

function checkPart(part, where, add) {
  const p = part.props ?? {}
  const name = part.typeName
  const long = (value, max, what) => {
    if (typeof value === 'string' && value.length > max) add(where, `${name}: ${what} is ${value.length} characters; keep it to ${max}`)
  }
  const count = (list, max, what) => {
    if (arrayOf(list).length > max) add(where, `${name}: ${arrayOf(list).length} ${what}; at most ${max}`)
  }
  if (name === 'Heading') long(p.text, L.title, 'the text')
  if (name === 'Bullets') {
    count(p.items, L.bullets, 'points')
    arrayOf(p.items).forEach((x) => long(x, L.bullet, 'a point'))
  }
  if (name === 'Callout') long(p.text, 160, 'the text')
  if (name === 'Code') {
    const lines = String(p.code ?? '').split('\n')
    if (lines.length > L.codeLines) add(where, `Code: ${lines.length} lines; at most ${L.codeLines}. Show only the lines the narration talks about`)
    const widest = Math.max(0, ...lines.map((x) => x.length))
    if (widest > L.codeColumns) add(where, `Code: a line is ${widest} characters; at most ${L.codeColumns}`)
  }
  if (name === 'Table') {
    count(p.headers, L.tableColumns, 'columns')
    count(p.rows, L.tableRows, 'rows')
    arrayOf(p.rows).forEach((row) => {
      if (arrayOf(row).length !== arrayOf(p.headers).length) add(where, 'Table: every row needs as many cells as there are headers')
      arrayOf(row).forEach((c) => long(c, L.cell, 'a cell'))
    })
    arrayOf(p.headers).forEach((c) => long(c, L.cell, 'a header'))
  }
  if (name === 'Array') {
    count(p.items, L.arrayItems, 'cells')
    arrayOf(p.items).forEach((x) => long(x, L.arrayItem, 'a cell'))
    long(p.label, L.label, 'the label')
    if (p.mark != null && !(Number.isInteger(p.mark) && p.mark >= 0 && p.mark < arrayOf(p.items).length)) {
      add(where, `Array: mark ${p.mark} is not a cell index (0 to ${arrayOf(p.items).length - 1})`)
    }
  }
  if (name === 'Transform') {
    for (const key of ['input', 'output']) {
      count(p[key], L.arrayItems, `${key} cells`)
      arrayOf(p[key]).forEach((x) => long(x, L.arrayItem, `an ${key} cell`))
    }
    long(p.operation, L.label, 'the operation')
  }
  if (name === 'Equation') {
    count(p.lines, L.equationLines, 'lines')
    arrayOf(p.lines).forEach((x) => long(x, L.equationColumns, 'a line'))
  }
  if (name === 'Plot') {
    long(p.label, L.label, 'the label')
    if (!(typeof p.from === 'number' && typeof p.to === 'number' && p.from < p.to)) add(where, 'Plot: from must be less than to')
    try {
      parseExpression(p.expression)
    } catch (error) {
      add(where, `Plot: ${error.message}`)
    }
  }
}

/** @returns {{ok: boolean, errors: {where: string, message: string}[], scenes: number, seconds: number}} */
export function validatePlan(source, subject = 'general') {
  const errors = []
  const add = (where, message) => errors.push({ where, message })
  let result
  try {
    result = parserFor(subject).parse(String(source ?? ''))
  } catch (error) {
    return { ok: false, errors: [{ where: 'plan', message: `Could not be parsed: ${error.message}` }], scenes: 0, seconds: 0 }
  }
  for (const e of result?.meta?.errors ?? []) {
    add(e.component ? `${e.component}${e.path ? ` ${e.path}` : ''}` : 'plan', e.message ?? String(e))
  }
  for (const name of result?.meta?.orphaned ?? []) add('plan', `"${name}" is defined but no scene or part uses it, so it is dropped`)
  for (const name of result?.meta?.unresolved ?? []) add('plan', `"${name}" is used but never defined`)
  const root = result?.root
  if (!root || root.typeName !== ROOT) {
    add('plan', `The root must be root = ${ROOT}("title", [scenes])`)
    return { ok: false, errors, scenes: 0, seconds: 0 }
  }
  if (typeof root.props.title === 'string' && root.props.title.length > L.title) add('Lesson', `The title is ${root.props.title.length} characters; keep it to ${L.title}`)
  const scenes = nodes(root.props.scenes)
  if (scenes.length < L.scenes[0] || scenes.length > L.scenes[1]) add('Lesson', `${scenes.length} scenes; between ${L.scenes[0]} and ${L.scenes[1]}`)
  let chars = 0
  scenes.forEach((scene, i) => {
    const where = `Scene ${i + 1}`
    const text = String(scene.props.narration ?? '')
    chars += text.length
    if (!text.trim()) add(where, 'The narration is empty')
    if (text.length > L.narration) add(where, `The narration is ${text.length} characters; at most ${L.narration}. Split the idea in two scenes`)
    if (/[`#*_<>{}[\]|\\]|https?:\/\//.test(text)) add(where, 'The narration has symbols that cannot be read aloud (markup, code, links); say it in words')
    const parts = nodes(scene.props.parts)
    if (parts.length < L.parts[0] || parts.length > L.parts[1]) add(where, `${parts.length} parts; between ${L.parts[0]} and ${L.parts[1]}`)
    parts.forEach((part, j) => checkPart(part, `${where}, part ${j + 1} (${part.typeName})`, add))
  })
  const seconds = Math.round(chars / L.charsPerSecond)
  if (seconds > L.maxSeconds) add('Lesson', `About ${seconds} seconds of narration; at most ${L.maxSeconds}`)
  return { ok: errors.length === 0, errors, scenes: scenes.length, seconds }
}
