import { readFileSync } from 'node:fs'

export function loadPrices(path) {
  return JSON.parse(readFileSync(path, 'utf8'))
}

// money = tokens × price, from prices.json. Cached input tokens are billed at the cached rate and
// the rest of the prompt at the regular input rate (when a cached rate is known). Returns null when
// the model is missing or its prices are null, so the report prints n/a instead of guessing.
export function tokenCost(prices, model, usage) {
  const m = prices.models?.[model]
  if (!m || m.input == null || m.output == null) return null
  const cached = usage.cached_tokens ?? 0
  const prompt = usage.prompt_tokens ?? 0
  const completion = usage.completion_tokens ?? 0
  const input = (Math.max(0, prompt - cached) / 1e6) * m.input
  const cachedCost = (cached / 1e6) * (m.cached_input ?? m.input)
  const output = (completion / 1e6) * m.output
  return input + cachedCost + output
}

// Cost of a run = the sum of the cost of every attempt (each call is billed).
export function runCost(prices, model, run) {
  const costs = (run.attempts ?? []).map((a) => tokenCost(prices, model, a.usage))
  if (costs.some((c) => c == null)) return null
  return costs.reduce((a, b) => a + b, 0)
}
