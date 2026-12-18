// Runs what can be run without an agent harness, against a model chosen by env (default: DeepSeek on Nebius):
//   node evals/run.mjs activation   -> does a model, shown the skill list, pick these skills for these prompts?
//   node evals/run.mjs quality      -> case 1: a plan from the skill's text vs from the generated catalogue prompt alone.
// It is a PROXY for the real evals (an agent with the skill installed): see README.md for what it does not cover.
import { readFileSync, writeFileSync } from 'node:fs'
import { validatePlan } from '../../../src/validate.js'

const here = new URL('.', import.meta.url)
const KEY = process.env.NEBIUS_API_KEY
const URL_ = process.env.EVAL_BASE_URL ?? 'https://api.tokenfactory.nebius.com/v1'
const MODEL = process.env.EVAL_MODEL ?? 'deepseek-ai/DeepSeek-V4.1-Flash-1017'
if (!KEY) throw new Error('set NEBIUS_API_KEY (or EVAL_* for another endpoint)')

async function chat(system, user, { json = false } = {}) {
  for (let attempt = 0; attempt < 5; attempt++) {
    const res = await fetch(`${URL_}/chat/completions`, {
      method: 'POST',
      headers: { authorization: `Bearer ${KEY}`, 'content-type': 'application/json' },
      body: JSON.stringify({ model: MODEL, messages: [{ role: 'system', content: system }, { role: 'user', content: user }], ...(json ? { response_format: { type: 'json_object' } } : {}) }),
    })
    if (res.status === 429 || res.status >= 500) { await new Promise((r) => setTimeout(r, 2000 * 2 ** attempt)); continue }
    const body = await res.json()
    return { text: body.choices[0].message.content ?? '', tokens: body.usage?.total_tokens ?? 0 }
  }
  throw new Error('the model endpoint kept failing')
}

const front = (path) => {
  const t = readFileSync(new URL(path, here), 'utf8')
  return { name: /^name: (.+)$/m.exec(t)[1], description: /^description: (.+)$/m.exec(t)[1], text: t }
}
const ours = [front('../SKILL.md'), front('../../educational-video/SKILL.md')]
// Skills that sit beside these in a real agent's list, so a trigger has competition.
const others = [
  ['code-review', 'Review the current diff or a pull request for correctness bugs.'],
  ['git-commits', 'Write commit messages in Conventional Commits format.'],
  ['repo', 'Create a repository or put its documentation (README, AGENTS.md, ROADMAP) and settings in order.'],
  ['search-first', 'Look for something that already exists before writing code or adding a dependency.'],
  ['docs-to-markdown', 'Convert PDF, DOCX, PPTX and XLSX files to Markdown before reading them.'],
  ['frontend', 'Design and build screens, pages and UI components for the web app.'],
  ['humanizer', 'Rewrite text so it sounds written by a person.'],
  ['update-config', 'Configure the agent harness settings, hooks and permissions.'],
]
const LIST = [...ours.map((s) => [s.name, s.description]), ...others].map(([n, d]) => `- ${n}: ${d}`).join('\n')

async function activation() {
  const { queries } = JSON.parse(readFileSync(new URL('activation-prompts.json', here), 'utf8'))
  const system = `You are a coding agent with these skills available. Given a user request, say which ONE skill you would load first, or none if no skill applies.\n${LIST}\nAnswer JSON: {"skill": "<name or none>"}`
  const rows = []
  for (const q of queries) {
    let hits = 0
    for (let i = 0; i < 3; i++) {
      const { text } = await chat(system, q.query, { json: true })
      const skill = String(JSON.parse(text).skill ?? 'none')
      if (ours.some((s) => s.name === skill)) hits++
    }
    rows.push({ query: q.query, should_trigger: q.should_trigger, rate: hits / 3, pass: (hits / 3 >= 0.5) === q.should_trigger })
  }
  const pass = rows.filter((r) => r.pass).length
  console.log(`activation: ${pass}/${rows.length} prompts behave as expected (3 runs each, threshold 0.5), model ${MODEL}`)
  for (const r of rows.filter((x) => !x.pass)) console.log(`  MISS rate=${r.rate.toFixed(2)} should_trigger=${r.should_trigger}: ${r.query}`)
  writeFileSync(new URL('results-activation.json', here), JSON.stringify({ model: MODEL, rows }, null, 1))
}

async function quality() {
  const prompt = JSON.parse(readFileSync(new URL('cases.json', here), 'utf8')).evals[0].prompt
  const skillText = ours[0].text.replace(/^---[\s\S]*?---\n/, '')
  const catalogue = readFileSync(new URL('../../../../backend/app/agents/openui/video-general.txt', here), 'utf8')
  const arms = {
    'skill text only': `You are working in the video package. Follow this skill.\n\n${skillText}\n\nAnswer with the plan only (OpenUI Lang, no prose, no code fence).`,
    // What the skill's step 0 has an agent do: read the subject's catalogue, then plan against it.
    'skill + the catalogue it points to': `You are working in the video package. Follow this skill.\n\n${skillText}\n\nThe catalogue of the subject (step 0):\n\n${catalogue}\n\nAnswer with the plan only (OpenUI Lang, no prose, no code fence).`,
    'catalogue prompt only': catalogue,
  }
  const out = {}
  for (const [arm, system] of Object.entries(arms)) {
    const runs = []
    for (let i = 0; i < 3; i++) {
      const { text, tokens } = await chat(system, prompt)
      const plan = text.replace(/^```\w*\n?|```$/gm, '').trim()
      const v = validatePlan(plan, 'general')
      const screens = (plan.match(/=\s*Screen\(/g) ?? []).length
      runs.push({ valid: v.ok, screens, twoScreens: screens === 2, tokens, errors: v.errors.slice(0, 2).map((e) => e.message) })
    }
    out[arm] = runs
    const ok = runs.filter((r) => r.valid && r.twoScreens).length
    console.log(`quality, ${arm}: ${ok}/3 valid with exactly two screens; tokens ${runs.map((r) => r.tokens).join(', ')}`)
    for (const r of runs.filter((x) => !x.valid)) console.log('   ', r.errors.join(' | ').slice(0, 200))
  }
  writeFileSync(new URL('results-quality.json', here), JSON.stringify({ model: MODEL, out }, null, 1))
}

const mode = process.argv[2]
if (mode === 'activation') await activation()
else if (mode === 'quality') await quality()
else console.log('usage: node evals/run.mjs activation|quality')
