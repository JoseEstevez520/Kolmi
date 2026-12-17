import { systemPrompt, userPrompt, validate, retryMessage } from './arms.mjs'

// One run = one arm × lesson × rep: a first attempt plus up to `maxRetries` retries, each retry
// getting the validation errors fed back. Returns the per-attempt usage and the final verdict.
export async function runOne({ arm, subject, client, lesson, source, workDir, dryRun, maxRetries, systemTokens }) {
  const system = systemPrompt(arm, { subject })
  const user = userPrompt(source, arm)
  let messages = [
    { role: 'system', content: system },
    { role: 'user', content: user },
  ]
  const attempts = []
  let result
  for (let n = 0; n <= maxRetries; n++) {
    const { text, usage, latencyMs } = await client.complete({ messages })
    const v = validate(arm, text, { subject, workDir, dryRun })
    attempts.push({
      n: n + 1,
      usage,
      latency_ms: latencyMs,
      valid: v.ok,
      skipped: v.skipped ?? false,
      errors: v.errors ?? [],
      output_chars: text.length,
      ...(v.scenes != null ? { scenes: v.scenes, seconds: v.seconds } : {}),
    })
    result = v
    if (v.ok) break
    messages = [
      ...messages,
      { role: 'assistant', content: text },
      { role: 'user', content: retryMessage(v.errors ?? []) },
    ]
  }
  const firstPrompt = attempts[0]?.usage?.prompt_tokens ?? 0
  return {
    arm,
    subject,
    lesson,
    ok: result.ok,
    attempts_count: attempts.length,
    system_tokens: systemTokens,
    system_share: systemTokens != null && firstPrompt ? systemTokens / firstPrompt : null,
    attempts,
  }
}
