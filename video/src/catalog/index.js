import { createLibrary, defineComponent } from '@openuidev/vue-lang'
import { z } from 'zod'
import { DESCRIPTIONS, ROOT, defineCore, defineStructure } from './core.js'
import { LIMITS as L } from './limits.js'
import { SETS, SET_NAMES } from '../sets/index.js'

export { LIMITS } from './limits.js'
export { ROOT } from './core.js'
export { SETS, SET_NAMES } from '../sets/index.js'
export const SUBJECTS = ['general', ...SET_NAMES]

/**
 * The library for a lesson of `subject`: the core parts plus that subject's set. `renderers` maps
 * a part's name to its renderer (the headless prompt and validator pass stubs). The parts come
 * from the registry (sets/index.js); core.js is untouched by a new subject.
 */
export function buildLibrary(renderers, subject = 'general') {
  if (!SUBJECTS.includes(subject)) throw new Error(`Unknown subject "${subject}"`)
  const component = (name, props, description) =>
    defineComponent({ name, props, description: description ?? DESCRIPTIONS[name], component: renderers[name] })
  const core = defineCore(component)
  const extra = Object.entries(subject === 'general' ? {} : SETS[subject].parts).map(([name, def]) =>
    component(name, def.props(), def.description),
  )
  const parts = [...Object.values(core), ...extra]
  const { Scene, Lesson } = defineStructure(component, parts)
  return createLibrary({ root: ROOT, components: [Lesson, Scene, ...parts] })
}

export const promptOptions = (subject) => ({
  preamble: `You write the plan of a short educational video as OpenUI Lang. A narrator reads each scene's narration while its parts are drawn, so the plan is the whole script and the whole picture; nothing else is made by hand.
Subject: ${subject}${subject === 'general' ? '' : ` (${SETS[subject].summary})`}.`,
  additionalRules: [
    `Use only the supplied course material, in its language. Do not invent facts.`,
    `${L.scenes[0]} to ${L.scenes[1]} scenes, one idea each, about ${L.maxSeconds / 4} to ${L.maxSeconds / 2} seconds of narration in all. Narration is plain spoken sentences: no markdown, no code, no symbols that cannot be read aloud.`,
    `Pieces are optional: a scene with a single Heading is fine. Pick the piece that shows the idea; never add one to fill space.`,
    `Respect each piece's limits: they are what fits on the screen. Count characters.`,
    `Every scene has at least one part, and the first part goes with the first sentence.`,
  ],
  examples: [EXAMPLES[subject] ?? EXAMPLES.general],
})

// The general example is the catalog's own; each set carries its example beside its parts.
const EXAMPLES = {
  general: `root = Lesson("Why we test", [intro, why])
intro = Scene("Before shipping, we check that the code does what we expect.", [Heading("Why we test")])
why = Scene("A test fails early, when fixing it is cheap. It also documents the expected behaviour.", [Bullets(["Fails early", "Documents behaviour"]), Callout("tip", "Write the test first.")])`,
  ...Object.fromEntries(Object.values(SETS).map((set) => [set.name, set.example])),
}
