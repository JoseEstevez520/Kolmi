import { createLibrary, defineComponent } from '@openuidev/vue-lang'
import { DESCRIPTIONS, ROOT, defineCore, defineStructure } from './core.js'
import { LIMITS as L } from './limits.js'
import { resolveSubject, subjects } from './subjects.js'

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
  const { set } = resolveSubject(subject)
  const component = (name, props, description) =>
    defineComponent({ name, props, description: description ?? DESCRIPTIONS[name], component: renderers[name] })
  const core = defineCore(component)
  const extra = Object.entries(set?.parts ?? {}).map(([name, def]) => component(name, def.props(), def.description))
  const parts = [...Object.values(core), ...extra]
  const { Scene, Video } = defineStructure(component, parts)
  return createLibrary({ root: ROOT, components: [Video, Scene, ...parts] })
}

const ENGINE_PREAMBLE = `You write the plan of a short narrated video as OpenUI Lang. A narrator reads each scene's narration while its parts are drawn, so the plan is the whole script and the whole picture; nothing else is made by hand.`
const ENGINE_EXAMPLE = `root = Video("Shipping a release", [intro, steps])
intro = Scene("Releasing is three steps, and each one has a check.", [Heading("Shipping a release")])
steps = Scene("First we test, then we tag, then we publish. A failed check stops the line.", [Bullets(["Test", "Tag", "Publish"]), Callout("note", "A failed check stops the line.")])`

export const promptOptions = (subject) => {
  const { domain, set } = resolveSubject(subject)
  return {
    preamble: `${domain?.preamble ?? ENGINE_PREAMBLE}${set ? `\nSubject: ${set.name} (${set.summary}).` : ''}`,
    additionalRules: [
      ...(domain?.rules ?? []),
      `${L.scenes[0]} to ${L.scenes[1]} scenes, about ${L.maxSeconds / 4} to ${L.maxSeconds / 2} seconds of narration in all. Narration is plain spoken sentences: no markdown, no code, no symbols that cannot be read aloud.`,
      `Pieces are optional: a scene with a single Heading is fine. Pick the piece that shows the idea; never add one to fill space.`,
      `Respect each piece's limits: they are what fits on the screen. Count characters.`,
      `Every scene has at least one part, and the first part goes with the first sentence.`,
    ],
    examples: [set?.example ?? domain?.example ?? ENGINE_EXAMPLE],
  }
}
