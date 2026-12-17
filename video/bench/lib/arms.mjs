import { readFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { validatePlan, promptOptions } from './openui.mjs'
import { jsonSchema, jsonToOpenUI, exampleJson } from './json-plan.mjs'
import { extractJson, stripCodeFence } from './text.mjs'
import { validateHyperFrames, validateRemotion } from './validate-tools.mjs'
import { validateSpec } from './spec-validate.mjs'

const HERE = dirname(fileURLToPath(import.meta.url))
const BENCH = resolve(HERE, '..')
const REPO = resolve(HERE, '..', '..', '..')

export const ARM_META = {
  a: { label: 'OpenUI Lang plan', note: 'system prompt: backend/app/agents/openui/video-<subject>.txt' },
  b: { label: 'Same plan as JSON', note: 'system prompt: JSON schema derived from the same zod schemas' },
  c: { label: 'HyperFrames HTML', note: 'system prompt: HyperFrames authoring guidance (hyperframes@0.10.46)' },
  d: { label: 'Remotion TSX', note: 'system prompt: Remotion agent guidance (remotion-dev/skills)' },
  e: { label: 'js-study-videos spec (.mjs)', note: 'system prompt: that series\' lib.mjs primitives + beat format + one example video' },
}

const promptsDir = resolve(BENCH, 'prompts')
const openuiPromptFile = (subject) => resolve(REPO, 'backend/app/agents/openui', `video-${subject}.txt`)

const read = (p) => readFileSync(p, 'utf8')
const hyperframesGuidance = () =>
  ['SKILL.md', 'format.md', 'explainer.md'].map((f) => read(resolve(promptsDir, 'hyperframes', f))).join('\n\n')
const remotionGuidance = () => read(resolve(promptsDir, 'remotion', 'markup.md'))

// The lesson instruction is identical across all arms; only the system prompt (format + rules)
// differs. This is what "the SAME instruction" means in the comparison.
export function userPrompt(source, arm) {
  // Arms (a), (b) and (e) describe a video as beats (a sentence and the state of the picture); (c) and (d) write
  // scenes by hand. Same material and goal for all; only the unit of the deliverable's wording differs.
  const unit = ['a', 'b', 'e'].includes(arm)
    ? 'Write the video: about a minute and a half, one idea per screen, one sentence and one change on screen per step.'
    : 'Write the video: a title and 3 to 5 scenes. Each scene is one idea — the narration the narrator reads aloud, and the visual(s) drawn while it is said.'
  return `Here is the course material to turn into a short educational video. Use only this material, in its own language; do not invent facts.

${source}

${unit}`
}

// The timing rule is the asymmetry of arms (c) and (d): they hand-write the timeline, so they get
// this extra instruction (and its tokens are counted in their input, as part of the prompt).
const timingRule = (unit) =>
  `Timing: set each scene's duration yourself. A scene lasts round(narration characters / 15) seconds (at least 2).${unit}`

function armASystem(subject) {
  return read(openuiPromptFile(subject))
}

function armBSystem(subject) {
  const po = promptOptions(subject)
  return [
    po.preamble.replace(/as OpenUI Lang/, 'as a single JSON object').replace(/ A piece keeps its identity across beats by its statement name, so reuse the same name to show the same thing changing, and a new name for something new\./, ' A piece keeps its identity across beats by its key in "pieces", so list the same key in later beats to show the same thing changing, and a new key for something new.'),
    '',
    '## Output format (JSON)',
    'Answer with one JSON object matching this schema. Every piece object has a "type" naming the component, plus that component\'s fields; "pieces" is an object keyed by the piece names that beats list in "show".',
    '```json',
    JSON.stringify(jsonSchema(subject), null, 2),
    '```',
    '',
    '## Example',
    '```json',
    JSON.stringify(exampleJson(subject), null, 2),
    '```',
    '',
    '## Rules',
    ...po.additionalRules,
    '',
    'Answer with a single JSON object only: no prose before or after it, no code fence, no comments.',
  ].join('\n')
}

function armCSystem() {
  return `${hyperframesGuidance()}

## Your task

Produce a HyperFrames composition for the lesson in the user message. Output each project file in a fenced code block labelled with its path, e.g. \`\`\`html path=index.html …\`\`\` and \`\`\`html path=compositions/scene1.html …\`\`\`. Keep the render contract from SKILL.md (clips with data-start / data-duration, timelines registered, no random or network). The narrator reads each scene's narration while its visuals are drawn.
${timingRule(' Use `data-start` and `data-duration` in seconds.')}`
}

function armDSystem() {
  return `${remotionGuidance()}

## Your task

Produce a Remotion composition for the lesson in the user message, as one TSX file in a fenced block labelled path=Root.tsx. Register the root with \`registerRoot\` and drive animation with \`useCurrentFrame()\` / \`interpolate()\` (no CSS transitions/animations). The narrator reads each scene's narration while its visuals are drawn.
${timingRule(' Use durationInFrames = round(characters / 15) * fps.')}`
}

function armESystem() {
  const dir = resolve(promptsDir, 'js-study-videos')
  return `You write narrated educational videos as a script file in the format of a series of study videos. The format and its helper library follow.

## The format
${read(resolve(dir, 'FORMAT.md'))}

## The helper library (lib.mjs), imported by every script
\`\`\`js
${read(resolve(dir, 'lib.mjs'))}
\`\`\`

## An example script (another video of the series)
\`\`\`js
${read(resolve(dir, '06-dom-cambiar.mjs'))}
\`\`\`

Answer with one script in a single \`\`\`js fenced block: the import line, any local helpers, and \`export default { title, beats }\`. The picture is yours to compose with the helpers and coordinates; keep every box inside the frame and its text inside its box.`
}

export function systemPrompt(armId, { subject }) {
  switch (armId) {
    case 'e':
      return armESystem()
    case 'a':
      return armASystem(subject)
    case 'b':
      return armBSystem(subject)
    case 'c':
      return armCSystem()
    case 'd':
      return armDSystem()
    default:
      throw new Error(`unknown arm "${armId}"`)
  }
}

// A plan's OpenUI source: strip a wrapping fence and take from the first `root =` line, so a stray
// sentence or fence around an otherwise-valid plan does not fail the whole run.
export function extractOpenUI(output) {
  const t = stripCodeFence(output)
  const idx = t.search(/root\s*=/)
  return idx >= 0 ? t.slice(idx).trim() : t.trim()
}

function validateA(output, subject) {
  const result = validatePlan(extractOpenUI(output), subject)
  return { ok: result.ok, errors: result.errors, scenes: result.beats, seconds: result.seconds }
}

function validateB(output, subject) {
  let json
  try {
    json = extractJson(output)
  } catch (e) {
    return { ok: false, errors: [{ where: 'plan', message: `Not valid JSON: ${e.message}` }] }
  }
  let source
  try {
    source = jsonToOpenUI(json, subject)
  } catch (e) {
    return { ok: false, errors: [{ where: 'plan', message: e.message }] }
  }
  const result = validatePlan(source, subject)
  return { ok: result.ok, errors: result.errors, scenes: result.beats, seconds: result.seconds }
}

export function validate(armId, output, { subject, workDir, dryRun }) {
  if (armId === 'a') return validateA(output, subject)
  if (armId === 'b') return validateB(output, subject)
  if (armId === 'c') {
    if (dryRun) return { ok: true, errors: [], skipped: true, note: 'dry-run: HyperFrames lint not run' }
    return validateHyperFrames(output, workDir)
  }
  if (armId === 'd') {
    if (dryRun) return { ok: true, errors: [], skipped: true, note: 'dry-run: tsc not run' }
    return validateRemotion(output, workDir)
  }
  if (armId === 'e') return validateSpec(output)
  throw new Error(`unknown arm "${armId}"`)
}

// The retry message fed back to the model after a failed attempt, so it can fix the plan.
export function retryMessage(errors) {
  const list = errors.map((e) => `- ${e.where}: ${e.message}`).join('\n')
  return `That plan failed validation. Fix each of these and write the whole corrected plan again:\n${list}`
}

// A deterministic, valid output for `--dry-run`, so the whole pipeline runs without a key or the
// network. Only used when BENCH_API_KEY is absent; the results are labelled `dry_run: true`.
export function dryRunOutput(armId, subject) {
  if (armId === 'a') return promptOptions(subject).examples[0]
  if (armId === 'b') return JSON.stringify(exampleJson(subject), null, 2)
  if (armId === 'c') {
    return '```html path=index.html\n<html data-duration="8" data-width="1920" data-height="1080">\n<body><div id="root" data-composition-id="main" data-duration="8"></div>\n<script>window.__timelines["main"] = gsap.timeline({paused:true});</script>\n</body></html>\n```'
  }
  if (armId === 'd') {
    return '```tsx path=Root.tsx\nimport {Composition} from "remotion";\nimport {registerRoot} from "remotion";\nexport const Root = () => null;\nregisterRoot(() => <Composition id="Lesson" component={Root} durationInFrames={240} fps={30} width={1920} height={1080} />);\n```'
  }
  if (armId === 'e') {
    return '```js\nimport { box } from "./lib.mjs";\nexport default { title: "Demo", beats: [{ say: "Hola.", code: ["a"], v: [box("x", 1085, 150, 300, 90, "1")] }] };\n```'
  }
  throw new Error(`unknown arm "${armId}"`)
}
