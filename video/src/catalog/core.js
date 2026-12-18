import { z } from 'zod'
import { LIMITS as L, STATES } from './limits.js'

// The engine's catalogue. A video is screens; a screen is a title, an optional side piece (code) and
// beats; a beat is what the narrator says and the state of the picture while it is said. The model
// never gives coordinates: the engine lays the pieces out and animates the difference between
// beats. A piece keeps its identity across beats by its statement name, so the same
// `name = Tree(...)` shown in two beats stays, moves and changes; a different name is a different piece.

export const ROOT = 'Video'

export const DESCRIPTIONS = {
  Video: 'The whole video: its title and its screens, in order. Always the root.',
  Screen: `One topic: its on-screen title, its beats, and optionally the code shown on the left the whole time. One to ${L.screens[1]} screens per video.`,
  Beat: `One step: what the narrator says (one or two plain sentences, at most ${L.say} characters, also shown as the subtitle), the named pieces shown on the right during it (left out or []: the same as the previous beat, so write them only when they change), the code line lit (0-based; only when its screen has Code), and the state of elements: a map of an element id to one of ${STATES.join(', ')}. An id with a dot ("tree.ul") names one piece's element; a bare id ("ul") lights every element called that in every piece, such as a page item and its node in a tree.`,
  Code: `The code on the left of a screen, one string per line (at most ${L.codeLines} lines of ${L.codeColumns} characters). Comments after // are drawn quiet.`,
  Cells: `A row of cells with their indexes: an array or a string split into characters. Element ids are "name.0", "name.1"... Up to ${L.cells} cells of ${L.cell} characters.`,
  Vars: `Variables: name and value pairs, one row each. Element ids are "name.<variable>". Up to ${L.vars} rows; a name at most ${L.varName} characters, a value at most ${L.varValue}.`,
  Table: `A two-column key and value table with a title. Element ids are "name.<key>". Up to ${L.tableRows} rows; a key at most ${L.tableKey} characters, a value at most ${L.tableValue}: keep cells to a word or two. The key is SHOWN, so write it as a word to read ("Luz", not "luz_sol"); the title is left out when it repeats the screen's.`,
  Tree: `A tree of labelled nodes, each [id, label, parent id]; the parent is left out for the root. The engine lays it out with connecting lines. Element ids are "name.<id>". Up to ${L.treeNodes} nodes, ${L.treeLeaves} leaves, a label at most ${L.treeLabel} characters.`,
  Browser: `A browser window with an address and a list of items [id, text]. Element ids are "name.<id>". Up to ${L.browserItems} items of at most ${L.itemText} characters; text after " | " is drawn quiet.`,
  List: `A plain list of items [id, text]. Element ids are "name.<id>". Up to ${L.browserItems} items of at most ${L.itemText} characters.`,
  Console: `Console output, one string per line. Element ids are "name.0", "name.1"... Up to ${L.consoleLines} lines of ${L.consoleLine} characters.`,
  Note: `One big line of text (a result, a rule). At most ${L.note} characters.`,
}

const pairs = z.array(z.array(z.string()))

/** The base pieces. `component(name, schema)` is buildLibrary's helper. */
export function defineCore(component) {
  const Code = component('Code', z.object({ lines: z.array(z.string()) }))
  const Cells = component(
    'Cells',
    z.object({ items: z.array(z.string()), label: z.string().optional(), index: z.boolean().optional().describe('Show the indexes under the cells (default true)') }),
  )
  const Vars = component('Vars', z.object({ entries: pairs.describe('[name, value] pairs') }))
  const Table = component('Table', z.object({ title: z.string(), rows: pairs.describe('[key, value] pairs') }))
  const Tree = component('Tree', z.object({ nodes: pairs.describe('[id, label, parent id?] per node') }))
  const Browser = component('Browser', z.object({ title: z.string().describe('The address, such as "menu.html"'), items: pairs.describe('[id, text] pairs') }))
  const List = component('List', z.object({ items: pairs.describe('[id, text, icon?] per item; the optional icon is a name from the icon list') }))
  const Console = component('Console', z.object({ lines: z.array(z.string()) }))
  const Note = component('Note', z.object({ text: z.string() }))
  return { Code, Cells, Vars, Table, Tree, Browser, List, Console, Note }
}

/** Structure: `pieces` are the refs a beat may show (base plus a set's). */
export function defineStructure(component, core, extra, { checks = false } = {}) {
  const pieces = [core.Cells, core.Vars, core.Table, core.Tree, core.Browser, core.List, core.Console, core.Note, ...extra]
  const Beat = component(
    'Beat',
    z.object({
      say: z.string(),
      show: z.array(z.union(pieces.map((p) => p.ref))).optional(),
      hl: z.union([z.number(), z.array(z.number())]).optional().describe('The code line lit (0-based), or several'),
      mark: z.record(z.string(), z.string()).optional().describe(`"id" or "piece.id": ${STATES.join(' | ')}`),
    }),
  )
  const Screen = component('Screen', z.object({ title: z.string(), beats: z.array(Beat.ref), code: core.Code.ref.optional() }))
  // `checks` exist only where the subject can run code: the validator evaluates each expression and compares it with what the video says.
  const checkProp = checks ? { checks: z.array(z.array(z.string())).optional().describe('[expression, expected JSON] pairs: the validator runs each expression and compares it with what the video says') } : {}
  const Video = component('Video', z.object({ title: z.string(), screens: z.array(Screen.ref), ...checkProp }), checks ? `${DESCRIPTIONS.Video} Claims to verify: [expression, expected JSON] pairs for numbers or results the narration states.` : undefined)
  return { Beat, Screen, Video }
}
