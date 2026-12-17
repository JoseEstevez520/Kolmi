#!/usr/bin/env node
// The benchmark runner. Four arms, N lessons, R reps, one OpenAI-compatible model.
//
//   node bench/run.mjs --arms a,b,c,d --lessons programming-map,maths-complete-square \
//     --reps 3 --model deepseek-flash
//
// Env: BENCH_BASE_URL, BENCH_API_KEY, BENCH_MODEL. With no key, only --dry-run works (it uses a
// deterministic in-process client and is labelled as such). The key is never printed or logged.
import { mkdirSync, writeFileSync, readFileSync, existsSync, createWriteStream } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import { createClient } from './lib/client.mjs'
import { systemPrompt, dryRunOutput, ARM_META } from './lib/arms.mjs'
import { runOne } from './lib/runner.mjs'

const HERE = dirname(fileURLToPath(import.meta.url))
const BENCH = HERE // run.mjs lives in bench/
const CAL_MARK = '\u0000calibrate'

function parseArgs(argv) {
  const args = { arms: ['a', 'b', 'c', 'd'], lessons: null, reps: 1, model: null, dryRun: false, temperature: 0, maxRetries: 2, out: resolve(BENCH, 'results') }
  const take = (i) => (argv[i + 1] === undefined || argv[i + 1].startsWith('--') ? null : argv[i + 1])
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i]
    if (a === '--arms') args.arms = String(take(i) ?? '').split(',').map((s) => s.trim()).filter(Boolean)
    else if (a === '--lessons') args.lessons = String(take(i) ?? '').split(',').map((s) => s.trim()).filter(Boolean)
    else if (a === '--reps') args.reps = Number(take(i))
    else if (a === '--model') args.model = take(i)
    else if (a === '--dry-run') args.dryRun = true
    else if (a === '--temperature') args.temperature = Number(take(i))
    else if (a === '--max-retries') args.maxRetries = Number(take(i))
    else if (a === '--out') args.out = take(i)
    else if (a === '--resume') args.resume = take(i)
    else if (a === '--help' || a === '-h') { printHelp(); process.exit(0) }
  }
  if (!args.model) args.model = process.env.BENCH_MODEL ?? 'deepseek-flash'
  return args
}

function printHelp() {
  console.log(`usage: node bench/run.mjs [flags]

  --arms a,b,c,d       arms to run (default: all four)
  --lessons id,id      lesson ids from bench/lessons/index.json (default: all)
  --reps N             repetitions per arm+lesson (default: 1)
  --model name         model id (default: $BENCH_MODEL or deepseek-flash)
  --temperature t      sampling temperature (default: 0)
  --max-retries n      retries after a failed validation (default: 2)
  --dry-run            run with a deterministic in-process client; no key, no network
  --out dir            results directory (default: bench/results)
  --resume file        continue a results file: runs and calibrations already in it are kept, only the
                       missing ones are made and appended (the provider's quota is small)

env: BENCH_BASE_URL, BENCH_API_KEY, BENCH_MODEL`)
}

function loadLessons(ids) {
  const manifest = JSON.parse(readFileSync(resolve(BENCH, 'lessons', 'index.json'), 'utf8'))
  const wanted = ids ?? Object.keys(manifest)
  return wanted.map((id) => {
    if (!manifest[id]) throw new Error(`unknown lesson "${id}"`)
    const source = readFileSync(resolve(BENCH, 'lessons', `${id}.md`), 'utf8')
    return { id, subject: manifest[id].subject, title: manifest[id].title, source }
  })
}

// The deterministic client for --dry-run. It returns a valid plan for each arm and fixed usage
// numbers, so the pipeline (validation, retry loop, JSONL, report) can be exercised end to end.
function dryRunFake(arm, subject) {
  return {
    model: 'fake-model',
    async complete({ messages }) {
      const isCal = messages.some((m) => m.role === 'user' && String(m.content) === CAL_MARK)
      return isCal
        ? { text: 'ok', usage: { prompt_tokens: 1200, completion_tokens: 1 }, latencyMs: 1 }
        : { text: dryRunOutput(arm, subject), usage: { prompt_tokens: 3000, completion_tokens: 400 }, latencyMs: 2 }
    },
  }
}

async function main() {
  const args = parseArgs(process.argv.slice(2))
  const lessons = loadLessons(args.lessons)
  for (const arm of args.arms) if (!ARM_META[arm]) throw new Error(`unknown arm "${arm}"`)

  const apiKey = process.env.BENCH_API_KEY
  const baseUrl = process.env.BENCH_BASE_URL ?? 'https://api.openai.com/v1'
  if (!args.dryRun && !apiKey) {
    throw new Error('BENCH_API_KEY is not set. Set it, or run with --dry-run.')
  }

  const ts = new Date().toISOString()
  const stamp = ts.replace(/[:.]/g, '-')
  const modelLabel = args.dryRun ? 'fake-model' : args.model
  mkdirSync(args.out, { recursive: true })
  const outPath = args.resume ? resolve(args.resume) : resolve(args.out, `${stamp}.jsonl`)
  // A resumed file keeps what it has: finished runs (by arm/lesson/rep) and measured system prompts.
  const done = new Set()
  const knownTokens = new Map()
  if (args.resume) {
    for (const raw of readFileSync(outPath, 'utf8').split('\n').filter(Boolean)) {
      const r = JSON.parse(raw)
      if (r.kind === 'run' && r.attempts?.length) done.add(`${r.arm}/${r.lesson}/${r.rep}`)
      if (r.kind === 'calibration') knownTokens.set(`${r.arm}/${r.subject}`, r.system_tokens)
    }
  }
  const stream = createWriteStream(outPath, { flags: 'a' })
  const line = (obj) => stream.write(JSON.stringify(obj) + '\n')

  if (!args.resume) line({ kind: 'meta', ts, model: modelLabel, dry_run: args.dryRun, flags: { arms: args.arms, lessons: args.lessons ?? Object.keys(Object.fromEntries(lessons.map((l) => [l.id, true]))), reps: args.reps, temperature: args.temperature, max_retries: args.maxRetries } })

  // Measure the system prompt's token count once per (arm, subject) with a calibration call, so
  // "system-prompt token share" is an API-reported count, not a tokenizer estimate. Calibration
  // calls are recorded separately and excluded from the arm token/money totals.
  const systemTokens = new Map(knownTokens)
  for (const lesson of lessons) {
    for (const arm of args.arms) {
      const key = `${arm}/${lesson.subject}`
      if (!systemTokens.has(key)) {
        const client = args.dryRun ? createClient({ fake: dryRunFake(arm, lesson.subject) }) : createClient({ baseUrl, apiKey, model: args.model, temperature: args.temperature })
        const system = systemPrompt(arm, { subject: lesson.subject })
        const { usage } = await client.complete({ messages: [{ role: 'system', content: system }, { role: 'user', content: CAL_MARK }] })
        systemTokens.set(key, usage.prompt_tokens)
        line({ kind: 'calibration', arm, subject: lesson.subject, system_chars: system.length, system_tokens: usage.prompt_tokens })
      }
    }
  }

  for (const lesson of lessons) {
    for (const arm of args.arms) {
      const client = args.dryRun
        ? createClient({ fake: dryRunFake(arm, lesson.subject) })
        : createClient({ baseUrl, apiKey, model: args.model, temperature: args.temperature })
      const sysTokens = systemTokens.get(`${arm}/${lesson.subject}`)
      for (let rep = 1; rep <= args.reps; rep++) {
        if (done.has(`${arm}/${lesson.id}/${rep}`)) {
          process.stdout.write(`# ${arm} ${lesson.id} rep ${rep}: already in the file, skipped\n`)
          continue
        }
        const record = await runOne({
          arm,
          subject: lesson.subject,
          client,
          lesson: lesson.id,
          source: lesson.source,
          workDir: resolve(BENCH, '.work', `${arm}-${lesson.id}-${rep}`),
          dryRun: args.dryRun,
          maxRetries: args.maxRetries,
          systemTokens: sysTokens,
        })
        record.kind = 'run'
        record.model = modelLabel
        record.dry_run = args.dryRun
        record.rep = rep
        line(record)
        process.stdout.write(`# ${record.arm} ${lesson.id} rep ${rep}: ok=${record.ok} attempts=${record.attempts_count}\n`)
      }
    }
  }

  stream.end()
  console.log(`\nresults written to ${outPath}`)
}

main().catch((err) => {
  console.error(`bench: ${err.message}`)
  process.exit(1)
})
