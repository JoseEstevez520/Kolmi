import { ICON_NAMES } from '../engine/icons.js'
import { createLibrary, defineComponent } from '@openuidev/lang-core'
import { DESCRIPTIONS, ROOT, defineCore, defineStructure } from './core.js'
import { LIMITS as L } from './limits.js'
import { enginePieces, resolveSubject, subjects } from './subjects.js'

export { LIMITS } from './limits.js'
export { ROOT } from './core.js'
export { resolveSubject, subjects }
export { DOMAINS } from '../domains/index.js'

/**
 * The library for a video of `subject` (see subjects.js): the base parts plus the parts of the
 * subject's set, if it has one. `renderers` maps a part's name to its renderer (the headless prompt
 * and validator pass stubs). Domains and sets come from the registry; nothing here names one.
 */
export function buildLibrary(renderers, subject = 'general') {
  const { set, domain } = resolveSubject(subject)
  const component = (name, props, description) =>
    defineComponent({ name, props, description: description ?? DESCRIPTIONS[name], component: renderers?.[name] ?? null })
  const core = defineCore(component)
  const extra = Object.entries({ ...enginePieces(domain, set), ...(set?.parts ?? {}) }).map(([name, def]) => component(name, def.props(), def.description))
  const { Beat, Screen, Video } = defineStructure(component, core, extra, { checks: Boolean(set?.verify) })
  return createLibrary({ root: ROOT, components: [Video, Screen, Beat, ...Object.values(core), ...extra] })
}

const ENGINE_PREAMBLE = `You write the plan of a short narrated video as OpenUI Lang. A narrator says each beat while the picture takes the state you describe, so the plan is the whole script and the whole picture. You never give coordinates: the engine lays pieces out and animates the change between beats. A piece keeps its identity across beats by its statement name, so reuse the same name to show the same thing changing, and a new name for something new.`
const ENGINE_EXAMPLE = `root = Video("Shipping a release", [s1])
s1 = Screen("Three checks", [b1, b2, b3], steps)
steps = Code(["test();", "tag();", "publish(); // only if both passed"])
queue = List([["t", "Test"], ["g", "Tag"], ["p", "Publish"]])
b1 = Beat("A release is three steps, and each one has a check.", [queue], [0])
b2 = Beat("First we test.", [queue], [0], {"queue.t": "solid"})
b3 = Beat("Publish only if the first two passed.", [queue], [2], {"queue.t": "ok", "queue.g": "ok", "queue.p": "solid"})`

export const promptOptions = (subject) => {
  const { domain, set } = resolveSubject(subject)
  return {
    preamble: `${domain?.preamble ?? ENGINE_PREAMBLE}${set ? `\nSubject: ${set.name} (${set.summary}).` : ''}`,
    additionalRules: [
      ...(domain?.rules ?? []),
      `${L.screens[0]} to ${L.screens[1]} screens of ${L.beats[0]} to ${L.beats[1]} beats; one sentence per beat, so one change on screen per sentence. About ${L.maxSeconds / 3} to ${L.maxSeconds / 1.5} seconds in all. What you say is plain spoken words: no markdown, no symbols that cannot be read aloud.`,
      `A beat lists every piece that stays visible; leave one out to make it leave. Use the same statement name to keep a piece, and light things with marks rather than redrawing them.`,
      `Some pieces take an optional icon (List items, Timeline events, Diagram nodes): only a name from this list, never another, and only when it makes the item easier to recognise: ${ICON_NAMES.join(', ')}.`,
      `Respect each piece's limits: they are what fits on the screen. Count characters. The right column holds about three small pieces at once.`,
    ],
    examples: [set?.example ?? domain?.example ?? ENGINE_EXAMPLE],
  }
}
