import { createLibrary, defineComponent } from '@openuidev/vue-lang'
import { z } from 'zod'
import { DESCRIPTIONS, ROOT, defineCore, defineStructure } from './core.js'
import { LIMITS as L } from './limits.js'
import { SETS, SET_NAMES } from './sets.js'

export { LIMITS } from './limits.js'
export { ROOT, SETS, SET_NAMES }
export const SUBJECTS = ['general', ...SET_NAMES]

/**
 * The library for a lesson of `subject`: the core parts plus that subject's set. `renderers` maps
 * a part's name to its renderer (the headless prompt and validator pass stubs).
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

const EXAMPLES = {
  general: `root = Lesson("Why we test", [intro, why])
intro = Scene("Before shipping, we check that the code does what we expect.", [Heading("Why we test")])
why = Scene("A test fails early, when fixing it is cheap. It also documents the expected behaviour.", [Bullets(["Fails early", "Documents behaviour"]), Callout("tip", "Write the test first.")])`,
  programming: `root = Lesson("Transform an array with map", [intro, demo])
intro = Scene("The map method builds a new array by applying a function to every element.", [Heading("Array.map")])
demo = Scene("Here each number is doubled. The original array does not change.", [Code("[1, 2, 3].map(x => x * 2)", "js"), Transform(["1", "2", "3"], "x => x * 2", ["2", "4", "6"])])`,
  maths: `root = Lesson("Completing the square", [intro, steps])
intro = Scene("We rewrite a quadratic so that its minimum can be read at once.", [Heading("Completing the square")])
steps = Scene("Half of the middle coefficient, squared, is added and subtracted. Then the first three terms form a perfect square.", [Equation(["x² + 6x + 5", "x² + 6x + 9 − 9 + 5", "(x + 3)² − 4"]), Plot("(x+3)^2-4", -7, 1, "y = (x + 3)² − 4")])`,
}
