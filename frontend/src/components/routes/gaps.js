// The gaps of a «write the code» exercise. In the code, `[[id]]` is a gap.

// Splits one line into text and gaps.
export function splitGaps(line) {
  return line
    .split(/(\[\[\w+\]\])/)
    .filter(Boolean)
    .map((part) => (part.startsWith('[[') ? { gap: part.slice(2, -2) } : { text: part }))
}

// What was typed against what is accepted: spaces at the ends and doubled ones don't count.
// `accept` is a list of strings, or a RegExp for a gap that takes free text.
export function gapRight(typed, accept) {
  const clean = String(typed || '').trim().replace(/\s+/g, ' ')
  if (accept instanceof RegExp) return accept.test(clean)
  return accept.includes(clean)
}
