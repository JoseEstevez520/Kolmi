import { PREFETCH_DELAY } from './explore-prefetch-constants.js'

// Debounced intent prefetch for Explore hints (related items and ghosts). A pointer or keyboard
// focus has to stay on the target for 500 ms; leaving before that cancels it, and touch never
// triggers it. Each target is sent at most once.
export function normalizeTitle(title) {
  return String(title ?? '')
    .trim()
    .replace(/\s+/g, ' ')
    .toLowerCase()
}

export function isIntentEvent(event) {
  if (!event) return true
  if (event.pointerType === 'touch') return false
  if (event.type === 'focus' || event.type === 'focusin') {
    const target = event.target
    if (target?.matches && !target.matches(':focus-visible')) return false
  }
  return true
}

export function prefetchTargetKey(target) {
  if (!target) return ''
  if (target.key) return String(target.key)
  return [
    target.sessionId ?? '',
    target.fromViewId ?? '',
    target.gesture ?? '',
    normalizeTitle(target.title),
  ].join('|')
}

export function createPrefetchScheduler({
  send,
  delay = PREFETCH_DELAY,
  setTimer = setTimeout,
  clearTimer = clearTimeout,
} = {}) {
  const sent = new Set()
  let timer = null
  let pending = null

  function cancel() {
    if (timer !== null) {
      clearTimer(timer)
      timer = null
    }
    pending = null
  }

  function schedule(target) {
    const key = prefetchTargetKey(target)
    if (!key || sent.has(key) || pending?.key === key) return
    cancel()
    pending = { key, target }
    timer = setTimer(() => {
      timer = null
      const current = pending
      pending = null
      if (!current || sent.has(current.key)) return
      sent.add(current.key)
      try {
        Promise.resolve(send?.(current.target)).catch(() => {})
      } catch {
        // Prefetch is invisible and best-effort.
      }
    }, delay)
    timer?.unref?.()
  }

  function reset() {
    cancel()
    sent.clear()
  }

  function hasSent(target) {
    return sent.has(typeof target === 'string' ? target : prefetchTargetKey(target))
  }

  return { schedule, cancel, reset, hasSent }
}
