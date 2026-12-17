// Writes the plan prompt of each subject: <out>/video-<subject>.txt (default ./prompts, every
// subject; `/` becomes `-`). `--subjects a,b` picks some. A host that cannot read the catalogue
// keeps a copy: `npm run prompt:kolmi` writes the three names its backend uses.
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { generateSystemPrompt } from '@openuidev/lang-core'
import { buildLibrary, promptOptions, subjects } from '../src/catalog/index.js'

const here = dirname(fileURLToPath(import.meta.url))
const args = process.argv.slice(2)
const flag = args.indexOf('--subjects')
const chosen = flag >= 0 ? args.splice(flag, 2)[1].split(',') : subjects()
const out = resolve(args[0] ?? resolve(here, '../prompts'))
mkdirSync(out, { recursive: true })
const stub = { render: () => null }
for (const subject of chosen) {
  const library = buildLibrary(new Proxy({}, { get: () => stub }), subject)
  const prompt = generateSystemPrompt({ library: library.toSpec(), promptOptions: promptOptions(subject) })
  writeFileSync(resolve(out, `video-${subject.replace('/', '-')}.txt`), prompt + '\n')
  console.log(`video-${subject.replace('/', '-')}.txt: ${prompt.length} characters`)
}
