import { z } from 'zod'
import { LIMITS as L } from './limits.js'

// The base catalogue: a video is scenes, a scene is the sentences that are spoken and the parts
// drawn while they are. Every video has these. A domain's sets (src/domains/*) add parts beside
// them; they never change them.

export const ROOT = 'Video'

export const DESCRIPTIONS = {
  Video: 'The whole video: its title and its scenes, in order. Always the root.',
  Scene: `One idea: what the narrator says (plain sentences, no markup, at most ${L.narration} characters) and the parts drawn while it is said. The parts appear one after another, in order, as the narration goes on, so the first part goes with the first sentence. One to ${L.parts[1]} parts.`,
  Heading: 'A big title for the idea. Few words.',
  Bullets: `A short list of points, up to ${L.bullets}, each a few words.`,
  Callout: 'An aside set apart: note, tip or warning. One sentence.',
  Code: `Code that is shown, as it would be copied: at most ${L.codeLines} lines of ${L.codeColumns} characters.`,
  Table: `Facts compared on the same points: headers and rows of short cells (at most ${L.tableColumns} columns and ${L.tableRows} rows).`,
}

/**
 * Define the core parts. `parts` is the union a scene accepts: these plus a set's.
 * `component(name, schema)` is the helper of buildLibrary, which attaches the renderer.
 */
export function defineCore(component, z_ = z) {
  const Heading = component('Heading', z_.object({ text: z_.string().max(L.title) }))
  const Bullets = component('Bullets', z_.object({ items: z_.array(z_.string().max(L.bullet)).max(L.bullets) }))
  const Callout = component(
    'Callout',
    z_.object({ kind: z_.enum(['note', 'tip', 'warning']), text: z_.string().max(160) }),
  )
  const Code = component(
    'Code',
    z_.object({
      code: z_.string(),
      language: z_.string().optional().describe('For the caption, such as "js" or "python"'),
    }),
  )
  const Table = component(
    'Table',
    z_.object({
      headers: z_.array(z_.string().max(L.cell)),
      rows: z_.array(z_.array(z_.string().max(L.cell))),
    }),
  )
  return { Heading, Bullets, Callout, Code, Table }
}

export function defineStructure(component, parts, z_ = z) {
  const Scene = component(
    'Scene',
    z_.object({ narration: z_.string().max(L.narration), parts: z_.array(z_.union(parts.map((p) => p.ref))) }),
  )
  const Video = component('Video', z_.object({ title: z_.string().max(L.title), scenes: z_.array(Scene.ref) }))
  return { Scene, Video }
}
