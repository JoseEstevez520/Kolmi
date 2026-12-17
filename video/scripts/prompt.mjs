// Writes the lesson-plan prompt of each subject: <out>/video-<subject>.txt (default ./prompts).
// Kolmi's backend cannot read the catalogue, so `npm run prompt:kolmi` writes them into
// backend/app/agents/openui; run it after changing the catalogue and commit the output (the
// frontend's `npm run page-prompt` does the same for pages).
import { mkdirSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { generateSystemPrompt } from '@openuidev/lang-core'
import { SUBJECTS, buildLibrary, promptOptions } from '../src/catalog/index.js'

const here = dirname(fileURLToPath(import.meta.url))
const out = resolve(process.argv[2] ?? resolve(here, '../prompts'))
mkdirSync(out, { recursive: true })
const stub = { render: () => null }
for (const subject of SUBJECTS) {
  const library = buildLibrary(new Proxy({}, { get: () => stub }), subject)
  const prompt = generateSystemPrompt({ library: library.toSpec(), promptOptions: promptOptions(subject) })
  writeFileSync(resolve(out, `video-${subject}.txt`), prompt + '\n')
  console.log(`video-${subject}.txt: ${prompt.length} characters`)
}
