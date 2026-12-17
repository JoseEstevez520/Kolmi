#!/usr/bin/env node
// Aggregates a results file (JSONL from run.mjs) by arm and lesson, and prints a markdown report:
// mean±sd of input/output/total tokens, retries, success rate, money, and the ratio of each arm
// against arm (a). A separate section prices generative-video models per second. Prices are read
// from bench/prices.json; unverifiable prices print n/a.
//
//   node bench/report.mjs [results/<file>.jsonl]     # default: the latest file in bench/results
import { readFileSync, readdirSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath, pathToFileURL } from 'node:url'
import { mean, std, meanStd } from './lib/aggregate.mjs'
import { loadPrices, runCost } from './lib/price.mjs'

const HERE = dirname(fileURLToPath(import.meta.url))
const BENCH = HERE // report.mjs lives in bench/
const prices = loadPrices(resolve(BENCH, 'prices.json'))

const ARM_NAMES = {
  a: 'a · OpenUI Lang',
  b: 'b · JSON',
  c: 'c · HyperFrames',
  d: 'd · Remotion',
}

function latestResults() {
  const dir = resolve(BENCH, 'results')
  const files = readdirSync(dir).filter((f) => f.endsWith('.jsonl')).sort()
  if (!files.length) throw new Error(`no results in ${dir}; run bench/run.mjs first`)
  return resolve(dir, files[files.length - 1])
}

export function readRuns(path) {
  return readFileSync(path, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l)).filter((r) => r.kind === 'run')
}

const runTotals = (run) => {
  const input = (run.attempts ?? []).reduce((a, x) => a + (x.usage?.prompt_tokens ?? 0), 0)
  const output = (run.attempts ?? []).reduce((a, x) => a + (x.usage?.completion_tokens ?? 0), 0)
  const total = (run.attempts ?? []).reduce((a, x) => a + (x.usage?.total_tokens ?? 0), 0)
  return { input, output, total }
}

const usd = (n) => {
  if (n == null) return 'n/a'
  const abs = Math.abs(n)
  const d = abs >= 1 ? 2 : abs >= 0.01 ? 4 : 6
  return `$${n.toFixed(d)}`
}

function cell(runs, pick) {
  const values = runs.map(pick)
  const m = mean(values)
  const s = std(values)
  return { m, s, values }
}

function ratio(armCell, aCell) {
  if (armCell.m == null || aCell?.m == null || aCell.m === 0) return 'n/a'
  return `${(armCell.m / aCell.m).toFixed(2)}×`
}

export function report(runs) {
  const lessons = [...new Set(runs.map((r) => r.lesson))]
  const arms = [...new Set(runs.map((r) => r.arm))]
  const model = runs[0]?.model
  const dryRun = runs[0]?.dry_run
  const out = []
  out.push(`# Video plan cost: four ways to make the same lesson`)
  out.push('')
  out.push(`- model: \`${model}\`${dryRun ? ' (**dry-run** — fake in-process client, labelled)' : ''}`)
  out.push(`- prices checked: ${prices.checked}`)
  out.push('')
  out.push('Tokens and money are the **total across all attempts** (a retry is billed too). ' +
    '`system_share` is the measured share of the first attempt\'s input tokens that is the arm\'s system prompt (calibration call, API-reported).')
  out.push('')

  for (const lesson of lessons) {
    const ls = runs.filter((r) => r.lesson === lesson)
    const subject = ls[0]?.subject
    out.push(`## Lesson: ${lesson} (${subject})`)
    out.push('')
    out.push('| arm | input tok | output tok | total tok | retries | success | sys share | money | vs (a) tok | vs (a) $ |')
    out.push('|---|--:|--:|--:|--:|--:|--:|--:|--:|--:|')

    const aRuns = ls.filter((r) => r.arm === 'a')
    const aTotal = aRuns.length ? cell(aRuns, (r) => runTotals(r).total) : null
    const aMoney = aRuns.length ? cell(aRuns, (r) => runCost(prices, process.env.PRICE_MODEL ?? model, r)) : null

    for (const arm of arms) {
      const rs = ls.filter((r) => r.arm === arm)
      const input = cell(rs, (r) => runTotals(r).input)
      const output = cell(rs, (r) => runTotals(r).output)
      const total = cell(rs, (r) => runTotals(r).total)
      const retries = cell(rs, (r) => r.attempts_count - 1)
      const share = cell(rs, (r) => r.system_share)
      const success = rs.filter((r) => r.ok).length / rs.length
      const money = cell(rs, (r) => runCost(prices, process.env.PRICE_MODEL ?? model, r))
      out.push(
        `| ${ARM_NAMES[arm] ?? arm} | ${meanStd(input.m, input.s)} | ${meanStd(output.m, output.s)} | ${meanStd(total.m, total.s)} | ${meanStd(retries.m, retries.s, 1)} | ${(success * 100).toFixed(0)}% | ${share.m == null ? 'n/a' : share.m.toFixed(2)} | ${usd(money.m)} | ${ratio(total, aTotal)} | ${ratio(money, aMoney)} |`,
      )
    }
    out.push('')
    const aSec = aRuns.length ? Math.round(mean(aRuns.map((r) => r.attempts?.[0]?.seconds ?? 0))) : null
    out.push(`Arm (a) narrates ~${aSec ?? 'n/a'} s for this lesson. The same narration is the deliverable of every arm.`)
    out.push('')
  }

  // Pooled note across lessons.
  out.push('## Reading')
  out.push('')
  out.push('The ratio column is each arm against arm (a). When an arm\'s ratio is **below 1.0×** it is ' +
    'cheaper than the OpenUI Lang plan; at or above 1.0× the compact format wins or ties. A ratio near 1 ' +
    '(within noise, one standard deviation overlapping) is **not** evidence of a difference: repeat with ' +
    'more reps before concluding. If the headline advantage is small or negative, say so plainly here rather ' +
    'than leaning on a favourable rounding.')
  out.push('')
  out.push('**Asymmetry:** arms (c) and (d) hand-write the timeline, so their prompt carries an extra ' +
    'timing instruction (scene duration = narration characters / 15 s) whose tokens are counted in their ' +
    'input. Arms (a) and (b) do not need it — the renderer derives timings from the measured voice.')
  out.push('')
  out.push(`**Unverified prices:** ${Object.entries(prices.models).filter(([, m]) => m.input == null || m.output == null).map(([k]) => `\`${k}\``).join(', ') || 'none'}. These print n/a rather than a guessed figure.`)

  out.push('')
  out.push('## Generative-video models (billed per second)')
  out.push('')
  out.push('These models sell the finished video by the second; there is no token comparison, only ' +
    '`price × lesson duration`. Durations are arm (a)\'s measured narration length per lesson.')
  out.push('')
  out.push('| model | $/s | source |')
  out.push('|---|--:|---|')
  for (const g of prices.gen_video_per_second ?? []) {
    out.push(`| ${g.model} | $${g.usd_per_second} | ${g.source} |`)
  }
  out.push('')
  const durations = [...new Set(runs.filter((r) => r.arm === 'a').map((r) => r.lesson))].map((lesson) => {
    const rs = runs.filter((r) => r.arm === 'a' && r.lesson === lesson)
    return { lesson, seconds: rs.length ? Math.round(mean(rs.map((r) => r.attempts?.[0]?.seconds ?? 0))) : 0 }
  })
  if (durations.length) {
    out.push('| model | ' + durations.map((d) => `${d.lesson} (${d.seconds}s)`).join(' | ') + ' |')
    out.push('|---|' + durations.map(() => '--:').join('|') + '|')
    for (const g of prices.gen_video_per_second ?? []) {
      out.push(`| ${g.model} | ` + durations.map((d) => usd(g.usd_per_second * d.seconds)).join(' | ') + ' |')
    }
    out.push('')
  }
  out.push('Per-second prices are from each vendor\'s own pricing page (URL and date in `bench/prices.json`). ' +
    'Sora 2 is listed for reference but its API was shut down in September 2026.')
  out.push('')

  return out.join('\n')
}

const isMain = process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href
if (isMain) {
  const path = process.argv[2] ? resolve(process.argv[2]) : latestResults()
  console.log(report(readRuns(path)))
}
