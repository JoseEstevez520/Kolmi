import { createParser } from '@openuidev/lang-core'
import { LIMITS as L, STATES } from './catalog/limits.js'
import { ROOT, buildLibrary } from './catalog/index.js'
import { allSetParts, pieceTable, resolveSubject } from './catalog/subjects.js'
import { arrayOf, checks } from './check.js'
import { checkIcon } from './engine/icons.js'
import { layoutVideo } from './engine/layout.js'
import { toVideo } from './engine/model.js'

// The plan check that stands before any voice or render is paid for. Each layer has messages
// written for the model that wrote the plan, so it can fix them on a retry:
//   1. OpenUI's own parser: syntax, unknown parts, missing or extra arguments, wrong types.
//   2. The limits the schema cannot express (lengths, counts, marks, lit lines).
//   3. The layout itself, run without a browser: whether each beat's pieces fit the frame.
// A fourth, the real rendering, runs in the browser (stage.js measureOverflow) before the render.
const parsers = new Map()

function parserFor(subject) {
  if (!parsers.has(subject)) parsers.set(subject, createParser(buildLibrary({}, subject).toJSONSchema(), ROOT))
  return parsers.get(subject)
}

const pairs = (list) => arrayOf(list).filter(Array.isArray)

function checkPiece(piece, where, add, ctx) {
  const p = piece.props ?? {}
  const name = piece.kind
  const { long, count } = checks(name, where, add)
  const each = (list, max, what) => arrayOf(list).forEach((x) => long(String(x), max, what))
  if (name === 'Cells') {
    count(p.items, L.cells, 'cells')
    each(p.items, L.cell, 'a cell')
    long(p.label, L.label, 'the label')
  } else if (name === 'Vars') {
    count(p.entries, L.vars, 'variables')
    pairs(p.entries).forEach(([n, v]) => { long(n, L.varName, 'a name'); long(v, L.varValue, 'a value') })
    if (arrayOf(p.entries).some((e) => !Array.isArray(e) || e.length < 2)) add(where, 'Vars: every entry is a [name, value] pair')
  } else if (name === 'Table') {
    count(p.rows, L.tableRows, 'rows')
    pairs(p.rows).forEach(([k, v]) => { long(k, L.tableKey, 'a key'); long(v, L.tableValue, 'a value') })
    if (arrayOf(p.rows).some((e) => !Array.isArray(e) || e.length < 2)) add(where, 'Table: every row is a [key, value] pair')
  } else if (name === 'Tree') {
    count(p.nodes, L.treeNodes, 'nodes')
    const ids = new Set(pairs(p.nodes).map((n) => n[0]))
    pairs(p.nodes).forEach(([id, label, parent]) => {
      long(label, L.treeLabel, 'a label')
      if (parent && !ids.has(parent)) add(where, `Tree: node "${id}" has parent "${parent}", which is not a node`)
    })
    if (arrayOf(p.nodes).some((e) => !Array.isArray(e) || e.length < 2)) add(where, 'Tree: every node is an [id, label, parent] array')
  } else if (name === 'Browser' || name === 'List') {
    count(p.items, L.browserItems, 'items')
    pairs(p.items).forEach(([, t]) => long(t, L.itemText, 'an item'))
    if (name === 'List') pairs(p.items).forEach((it) => checkIcon(it[2], where, add, 'List'))
    if (name === 'Browser') long(p.title, L.browserTitle, 'the address')
    if (arrayOf(p.items).some((e) => !Array.isArray(e) || e.length < 2)) add(where, `${name}: every item is an [id, text] pair`)
  } else if (name === 'Console') {
    count(p.lines, L.consoleLines, 'lines')
    each(p.lines, L.consoleLine, 'a line')
  } else if (name === 'Note') {
    long(p.text, L.note, 'the text')
  }
  const extra = allSetParts()[name]
  if (extra) extra.check(p, where, add, ctx)
}

/** @returns {{ok: boolean, errors: {where: string, message: string}[], beats: number, seconds: number, title: string, says: string[]}} */
export function validatePlan(source, subject = 'general', ctx = {}) {
  const errors = []
  const add = (where, message) => errors.push({ where, message })
  let result
  try {
    result = parserFor(subject).parse(String(source ?? ''))
  } catch (error) {
    return { ok: false, errors: [{ where: 'plan', message: `Could not be parsed: ${error.message}` }], beats: 0, seconds: 0, title: '', says: [] }
  }
  for (const e of result?.meta?.errors ?? []) add(e.component ? `${e.component}${e.path ? ` ${e.path}` : ''}` : 'plan', e.message ?? String(e))
  for (const name of result?.meta?.orphaned ?? []) add('plan', `"${name}" is defined but nothing uses it, so it is dropped`)
  for (const name of result?.meta?.unresolved ?? []) add('plan', `"${name}" is used but never defined`)
  const root = result?.root
  if (!root || root.typeName !== ROOT) {
    add('plan', `The root must be root = ${ROOT}("title", [screens])`)
    return { ok: false, errors, beats: 0, seconds: 0, title: '', says: [] }
  }
  const video = toVideo(root)
  if (video.title.length > L.title_video) add('Video', `The title is ${video.title.length} characters; keep it to ${L.title_video}`)
  if (video.screens.length < L.screens[0] || video.screens.length > L.screens[1]) add('Video', `${video.screens.length} screens; between ${L.screens[0]} and ${L.screens[1]}`)
  const says = []
  let chars = 0
  let total = 0
  video.screens.forEach((screen, si) => {
    const sw = `Screen ${si + 1}`
    if (screen.title.length > L.title) add(sw, `The title is ${screen.title.length} characters; keep it to ${L.title}`)
    if (screen.beats.length < L.beats[0] || screen.beats.length > L.beats[1]) add(sw, `${screen.beats.length} beats; between ${L.beats[0]} and ${L.beats[1]}`)
    if (screen.code) {
      if (screen.code.length > L.codeLines) add(sw, `Code: ${screen.code.length} lines; at most ${L.codeLines}. Show only the lines the narration talks about`)
      const widest = Math.max(0, ...screen.code.map((x) => x.length))
      if (widest > L.codeColumns) add(sw, `Code: a line is ${widest} characters; at most ${L.codeColumns}`)
    }
    const shown = new Set(screen.beats.flatMap((b) => b.show.filter((x) => x.kind === 'Image').map((x) => x.name)))
    if (shown.size > 1) add(sw, `${shown.size} images on one screen (${[...shown].join(', ')}): an image takes the whole height, so give each its own screen`)
    screen.beats.forEach((beat, bi) => {
      total += 1
      const where = `${sw}, beat ${bi + 1}`
      says.push(beat.say)
      chars += beat.say.length
      if (!beat.say.trim()) add(where, 'It says nothing: every beat is a sentence of narration')
      if (beat.say.length > L.say) add(where, `It says ${beat.say.length} characters; at most ${L.say}. One or two short sentences per beat`)
      if (/[`#*_<>{}[\]|\\]|https?:\/\//.test(beat.say)) add(where, 'It has symbols that cannot be read aloud (markup, code, links); say it in words')
      // A beat that looks exactly like the one before it leaves the viewer with nothing to follow while the voice goes on.
      const before = bi ? screen.beats[bi - 1] : null
      const sameLook = (a, b) => JSON.stringify([a.show.map((p) => [p.id, p.props]), a.hl, a.mark]) === JSON.stringify([b.show.map((p) => [p.id, p.props]), b.hl, b.mark])
      if (before && sameLook(beat, before)) add(where, 'It shows exactly what the beat before it showed: light something else, show another piece, or join the two sentences in one beat')
      if (beat.show.length > 4) add(where, `${beat.show.length} pieces at once; at most 4`)
      beat.show.forEach((piece) => {
        if (!piece.named) add(where, `A ${piece.kind} written inline has no name, so it cannot keep its place between beats; write it as name = ${piece.kind}(...) and use the name`)
        checkPiece(piece, `${where}, ${piece.name} (${piece.kind})`, add, ctx)
      })
      beat.hl.forEach((n) => {
        // Lit lines on a screen without code light nothing: harmless, so it is not an error.
        if (screen.code && (n < 0 || n >= screen.code.length)) add(where, `Line ${n} does not exist: the code has lines 0 to ${screen.code.length - 1}`)
      })
      for (const [key, state] of Object.entries(beat.mark)) {
        if (!STATES.includes(state)) add(where, `Mark ${JSON.stringify(key)}: "${state}" is not a state; use ${STATES.join(', ')}`)
        if (!key.trim() || key !== key.trim() || /["'`]/.test(key)) add(where, `Mark ${JSON.stringify(key)}: write an element id ("ul") or a piece's element ("tree.ul"), with no quotes or edge spaces`)
      }
    })
  })
  if (video.checks.length) {
    const verify = resolveSubject(subject).set?.verify
    if (!verify) add('Video', 'checks run code, and only the programming subject can: leave them out here')
    else if (video.checks.length > 12) add('Video', `${video.checks.length} checks; at most 12`)
    else verify(video.checks, (where, message) => add(where, message))
  }
  if (total > L.totalBeats) add('Video', `${total} beats; at most ${L.totalBeats}`)
  const seconds = Math.round(chars / L.charsPerSecond + total * L.pause)
  if (seconds > L.maxSeconds) add('Video', `About ${seconds} seconds; at most ${L.maxSeconds}`)
  // The layout, run for real: does each beat fit, and does every mark land on something?
  if (!errors.length) {
    layoutVideo(video, pieceTable()).forEach((b, i) => b.problems.forEach((m) => add(`Beat ${i + 1}`, m)))
  }
  return { ok: errors.length === 0, errors, beats: total, seconds, title: video.title, says, subtitles: Boolean(resolveSubject(subject).domain?.subtitles) }
}
