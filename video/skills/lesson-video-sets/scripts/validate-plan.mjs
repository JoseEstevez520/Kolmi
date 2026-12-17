#!/usr/bin/env node
// Validate a lesson plan written in OpenUI Lang — the loop of the "make a video" workflow.
// Reads the plan from a file or stdin, checks it with the package's own validator, and prints
// what to fix. The errors are written for the model that wrote the plan, so fix and re-run.

import { readFileSync } from 'node:fs'
import { validatePlan } from '../../../src/validate.js'

const HELP = `Usage: node scripts/validate-plan.mjs [OPTIONS] [PLAN_FILE]

Validate a lesson plan in OpenUI Lang (root = Lesson(...) and Scene assignments).

Options:
  --subject SUBJECT   The subject whose parts are allowed (default: general)
  --json              Print the result as JSON to stdout
  --help, -h          Show this help

Input: PLAN_FILE, or stdin when omitted.

Examples:
  node scripts/validate-plan.mjs plan.lang --subject maths
  cat plan.lang | node scripts/validate-plan.mjs --subject programming

Exit codes: 0 valid · 1 invalid (fix the errors and re-run) · 2 usage error.
`

const args = process.argv.slice(2)
let subject = 'general'
let json = false
let file = null

for (let i = 0; i < args.length; i++) {
  const a = args[i]
  if (a === '--help' || a === '-h') {
    process.stdout.write(HELP)
    process.exit(0)
  } else if (a === '--json') {
    json = true
  } else if (a === '--subject') {
    subject = args[++i]
    if (subject === undefined) {
      process.stderr.write(`Error: --subject needs a value.\n\n${HELP}`)
      process.exit(2)
    }
  } else if (a.startsWith('--subject=')) {
    subject = a.slice('--subject='.length)
  } else if (a.startsWith('-')) {
    process.stderr.write(`Error: unknown option "${a}".\n\n${HELP}`)
    process.exit(2)
  } else {
    file = a
  }
}

let source
try {
  source = file ? readFileSync(file, 'utf8') : readFileSync(0, 'utf8')
} catch (error) {
  process.stderr.write(`Error: could not read ${file ?? 'stdin'}: ${error.message}\n`)
  process.exit(2)
}

const result = validatePlan(source, subject)

if (json) {
  process.stdout.write(JSON.stringify(result) + '\n')
} else if (result.ok) {
  process.stdout.write(`valid: ${result.scenes} scene${result.scenes === 1 ? '' : 's'}, about ${result.seconds} s of narration\n`)
} else {
  for (const e of result.errors) process.stdout.write(`${e.where}: ${e.message}\n`)
  process.stdout.write(`invalid: ${result.errors.length} problem${result.errors.length === 1 ? '' : 's'}\n`)
}

process.exit(result.ok ? 0 : 1)
