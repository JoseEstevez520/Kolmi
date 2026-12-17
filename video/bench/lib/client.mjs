import OpenAI from 'openai'
import { extractUsage } from './usage.mjs'

// An OpenAI-compatible client. `fake` lets the tests and `--dry-run` substitute a deterministic
// in-process client; a real run uses the `openai` npm package against BENCH_BASE_URL. The key is
// only ever passed to the SDK, never logged.
export function createClient({ baseUrl, apiKey, model, fake, temperature = 0, maxTokens }) {
  if (fake) return wrapFake(fake)
  if (!apiKey) throw new Error('BENCH_API_KEY is required (or pass a fake client / --dry-run)')
  const openai = new OpenAI({ baseURL: baseUrl, apiKey })
  return {
    model,
    async complete({ messages }) {
      const started = Date.now()
      const completion = await openai.chat.completions.create({
        model,
        messages,
        temperature,
        ...(maxTokens ? { max_tokens: maxTokens } : {}),
      })
      const latencyMs = Date.now() - started
      const text = completion.choices?.[0]?.message?.content ?? ''
      return { text, usage: extractUsage(completion), latencyMs }
    },
  }
}

function wrapFake(fake) {
  return {
    model: fake.model ?? 'fake-model',
    async complete(args) {
      const { text, usage = {}, latencyMs = 0 } = await fake.complete(args)
      return {
        text,
        usage: {
          prompt_tokens: usage.prompt_tokens ?? 0,
          completion_tokens: usage.completion_tokens ?? 0,
          total_tokens:
            usage.total_tokens ?? (usage.prompt_tokens ?? 0) + (usage.completion_tokens ?? 0),
          reasoning_tokens:
            usage.reasoning_tokens ?? usage.completion_tokens_details?.reasoning_tokens ?? null,
          cached_tokens: usage.cached_tokens ?? usage.prompt_tokens_details?.cached_tokens ?? null,
        },
        latencyMs,
      }
    },
  }
}
