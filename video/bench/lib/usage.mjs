// Usage is taken from the API's `usage` object, never estimated with a tokenizer. The shape
// varies a little across providers, so this normalises the fields we record.
export function extractUsage(completion) {
  const u = completion?.usage ?? {}
  const completionDetails = u.completion_tokens_details ?? {}
  const promptDetails = u.prompt_tokens_details ?? {}
  const prompt = u.prompt_tokens ?? 0
  const completionTokens = u.completion_tokens ?? 0
  return {
    prompt_tokens: prompt,
    completion_tokens: completionTokens,
    total_tokens: u.total_tokens ?? prompt + completionTokens,
    reasoning_tokens: completionDetails.reasoning_tokens ?? null,
    cached_tokens: promptDetails.cached_tokens ?? null,
  }
}
