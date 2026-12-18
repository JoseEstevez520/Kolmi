// Generates the web agent's system prompts from the page catalogue (src/lib/openui/catalog.js)
// and writes them into the backend, which cannot read the catalogue itself.
//
//   page.txt        the full prompt, for a model called directly (no Gateway)
//   page.spec.json  the serialized library spec
//   chat.spec.json  the chat catalogue (Answer, its parts, Sources, Proposal), which the streamed
//                    chat prompt (backend/app/agents/prompts.py) lists its parts from
//   page.gateway.txt the `cloud: true` configuration block for the OpenUI Gateway, which
//                    assembles the prompt from it and validates and repairs the output
//   course.txt      the course catalogue's prompt, for the `openui` blocks of a course's screens
//   course.spec.json its spec, which says what a course's block may use
//   explore.spec.json only the pieces Explore's library adds (Voices, Narration): the backend checks
//                    the pieces it builds against it, and the page prompt never mentions them
//
// Run with `npm run page-prompt` whenever the catalogue changes, and commit the output.
import { execFileSync } from 'node:child_process'
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { generateSystemPrompt } from '@openuidev/lang-core'
import { chatLibrary } from '../src/lib/openui/chat-prompt.js'
import { coursePromptOptions, promptOptions } from '../src/lib/openui/prompt-options.js'
import { EXPLORE_ONLY } from '../src/lib/openui/catalog.js'
import { courseLibrary, exploreLibrary } from '../src/lib/openui/prompt.js'

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..')
const outDir = resolve(root, '../backend/app/agents/openui')
mkdirSync(outDir, { recursive: true })

execFileSync(
  'npx',
  [
    'openui',
    'generate',
    'src/lib/openui/prompt.js',
    '--no-interactive',
    '--export',
    'library',
    '--prompt-options',
    'promptOptions',
    '--out',
    resolve(outDir, 'page.txt'),
  ],
  { cwd: root, stdio: 'inherit', env: { ...process.env, OPENUI_TELEMETRY_DISABLED: '1' } },
)

const spec = JSON.parse(readFileSync(resolve(outDir, 'page.spec.json'), 'utf8'))
const gateway = generateSystemPrompt({ cloud: true, library: spec, promptOptions })
writeFileSync(resolve(outDir, 'page.gateway.txt'), gateway + '\n')
console.log(`Written Gateway prompt to ${resolve(outDir, 'page.gateway.txt')}`)

writeFileSync(resolve(outDir, 'chat.spec.json'), JSON.stringify(chatLibrary.toSpec(), null, 2) + '\n')
console.log(`Written chat spec to ${resolve(outDir, 'chat.spec.json')}`)

const course = generateSystemPrompt({ library: courseLibrary.toSpec(), promptOptions: coursePromptOptions })
writeFileSync(resolve(outDir, 'course.txt'), course + '\n')
writeFileSync(resolve(outDir, 'course.spec.json'), JSON.stringify(courseLibrary.toSpec(), null, 2) + '\n')
console.log(`Written course prompt to ${resolve(outDir, 'course.txt')}`)

// Only what Explore's library adds, and where it may stand in a page: the page prompt (above) is
// left exactly as it was, so the view writer never learns of them.
const exploreSpec = exploreLibrary.toSpec()
const pageDef = exploreSpec.schema.$defs.Page
const extra = {
  components: Object.fromEntries(EXPLORE_ONLY.map((name) => [name, exploreSpec.components[name]])),
  defs: Object.fromEntries(EXPLORE_ONLY.map((name) => [name, exploreSpec.schema.$defs[name]])),
  blocks: ['Voices', 'Narration'],
}
if (!pageDef) throw new Error('the explore spec has no Page')
writeFileSync(resolve(outDir, 'explore.spec.json'), JSON.stringify(extra, null, 2) + '\n')
console.log(`Written explore pieces to ${resolve(outDir, 'explore.spec.json')}`)
