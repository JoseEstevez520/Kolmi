// Moving through a lesson: which block is on screen and how the keyboard steps through it. Every
// place the page can rest on carries `data-snap` — a block, or each step of a scene.
export const HEADER_PX = 56

export const reducedMotion = () => window.matchMedia?.('(prefers-reduced-motion: reduce)').matches

export function scrollToEl(el) {
  el?.scrollIntoView({ behavior: reducedMotion() ? 'auto' : 'smooth', block: 'start' })
}

// The block on screen: the last one whose top has gone past the upper part of the window.
export function blockOnScreen(blocks) {
  const line = window.innerHeight * 0.45
  let at = 0
  blocks.forEach((b, i) => {
    if (b.el && b.el.getBoundingClientRect().top <= line) at = i
  })
  return at
}

// The next (or previous) place to rest on.
export function stepBy(direction) {
  const points = [...document.querySelectorAll('[data-snap]')]
  const tops = points.map((p) => p.getBoundingClientRect().top)
  const here = HEADER_PX + 4
  const i = direction > 0 ? tops.findIndex((t) => t > here) : tops.findLastIndex((t) => t < HEADER_PX - 4)
  if (i < 0) return false
  scrollToEl(points[i])
  return true
}

// Arrows, page keys and space move through the lesson, but never take the keys from a field, and
// leave space to whatever button or link has the focus.
export function stepKey(e) {
  if (e.altKey || e.ctrlKey || e.metaKey || e.shiftKey || e.defaultPrevented) return
  if (e.target.closest?.('input, textarea, select, [contenteditable]')) return
  if (e.key === ' ' && e.target.closest?.('button, a')) return
  const step = { ArrowRight: 1, ArrowDown: 1, PageDown: 1, ' ': 1, ArrowLeft: -1, ArrowUp: -1, PageUp: -1 }[e.key]
  if (!step) return
  if (stepBy(step)) e.preventDefault()
}
