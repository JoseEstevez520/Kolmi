// Mean and (sample) standard deviation over the repetitions of one arm+lesson cell.
export function mean(xs) {
  const ys = xs.filter((x) => typeof x === 'number' && Number.isFinite(x))
  return ys.length ? ys.reduce((a, b) => a + b, 0) / ys.length : null
}

export function std(xs) {
  const ys = xs.filter((x) => typeof x === 'number' && Number.isFinite(x))
  if (ys.length < 2) return null
  const m = ys.reduce((a, b) => a + b, 0) / ys.length
  return Math.sqrt(ys.reduce((a, b) => a + (b - m) ** 2, 0) / (ys.length - 1))
}

export function sum(xs) {
  return xs.reduce((a, b) => a + b, 0)
}

export const round = (n, digits = 2) => (n == null ? null : Number(n.toFixed(digits)))

// Format a mean±std pair, or "n/a" when either side is missing (null price, single rep, etc.).
export function meanStd(m, s, digits = 0) {
  if (m == null) return 'n/a'
  const mm = digits ? m.toFixed(digits) : String(Math.round(m))
  const ss = s == null ? '–' : (digits ? s.toFixed(digits) : String(Math.round(s)))
  return `${mm} ± ${ss}`
}
