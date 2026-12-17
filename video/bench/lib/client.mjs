import OpenAI from 'openai'
import { extractUsage } from './usage.mjs'

// An OpenAI-compatible client. `fake` lets the tests and `--dry-run` substitute a deterministic
// in-process client; a real run uses the `openai` npm package against BENCH_BASE_URL. The key is
// only ever passed to the SDK, never logged.
export function createClient({ baseUrl, apiKey, model, fake, temperature = 0, maxTokens }) {
  if (fake) return wrapFake(fake)
  if (!apiKey) throw new Error('BENCH_API_KEY is required (or pass a fake client / --dry-run)')
  // The SDK's own two quick retries are not enough for a provider that drops for minutes, so
  // `withBackoff` below waits and tries again (429 and 5xx only; a 4xx is a bug and surfaces).
  const openai = new OpenAI({ baseURL: baseUrl, apiKey, maxRetries: 0 })
  return {
    model,
    async complete({ messages }) {
      const started = Date.now()
      const completion = await withBackoff(() =>
        openai.chat.completions.create({
          model,
          messages,
          temperature,
          ...(maxTokens ? { max_tokens: maxTokens } : {}),
        }),
      )
      const latencyMs = Date.now() - started
      const text = completion.choices?.[0]?.message?.content ?? ''
      return { text, usage: extractUsage(completion), latencyMs }
    },
  }
}

export const RETRYABLE = (error) => {
  const status = error?.status
  return status === 429 || (status >= 500 && status < 600) || (status === undefined && /ECONN|ETIMEDOUT|fetch failed|socket/i.test(String(error?.message ?? error?.cause?.code ?? '')))
}

/** Retry a call that failed for a reason the provider will get over: wait 3, 6, 12 ... up to 60 s. */
export async function withBackoff(fn, { tries = 8, baseMs = 3000, sleep = (ms) => new Promise((r) => setTimeout(r, ms)), log = (m) => process.stderr.write(m + '\n') } = {}) {
  for (let attempt = 1; ; attempt++) {
    try {
      return await fn()
    } catch (error) {
      if (attempt >= tries || !RETRYABLE(error)) throw error
      const wait = Math.min(60000, baseMs * 2 ** (attempt - 1))
      log(`# provider said ${error.status ?? error.message} (try ${attempt}/${tries}); waiting ${wait / 1000}s`)
      await sleep(wait)
    }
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
