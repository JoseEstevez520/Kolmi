// A deterministic in-process client for the tests: it returns the scripted outputs in order and a
// fixed usage block, so the retry loop and aggregation are exact.
export function scriptedClient(outputs, usage = { prompt_tokens: 3000, completion_tokens: 400, total_tokens: 3400 }) {
  let i = 0
  return {
    model: 'fake',
    async complete() {
      const text = outputs[Math.min(i, outputs.length - 1)]
      i += 1
      return { text, usage: { ...usage }, latencyMs: 5 }
    },
  }
}
