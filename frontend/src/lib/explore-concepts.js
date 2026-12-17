// Internal concept links in Explore's Markdown: `[synapse](concept:synapse)`. The word opens a
// Curio card anchored to it, and "see more" asks for the concept's own view with the paragraph
// as the span piece.
export const CONCEPT_SCHEME = 'concept:'

export function conceptFromHref(href) {
  if (typeof href !== 'string' || !href.startsWith(CONCEPT_SCHEME)) return null
  const raw = href.slice(CONCEPT_SCHEME.length)
  let concept = raw
  try {
    concept = decodeURIComponent(raw)
  } catch {
    // Keep the raw word if the link is not valid percent-encoding.
  }
  return concept.trim() || null
}

export function conceptLinkFromTarget(target) {
  if (!target || typeof target.closest !== 'function') return null
  const link = target.closest('a[href^="concept:"]')
  return link || null
}

export function conceptParagraph(link) {
  if (!link || typeof link.closest !== 'function') return ''
  const block = link.closest('p, li, td, th, blockquote, dd, dt, figcaption, h1, h2, h3, h4, h5, h6')
  const text = (block || link).textContent || ''
  return text.replace(/\s+/g, ' ').trim().slice(0, 1600)
}

// The word at a character offset of a text. An offset at either edge of a word counts as inside
// it; an offset in whitespace or punctuation finds none. Intl.Segmenter gives the browser's own
// idea of a word in any language; the regex is the fallback where it is missing.
const WORD = /[\p{L}\p{N}]+(?:['’\-][\p{L}\p{N}]+)*/gu

export function wordAround(text, offset) {
  const source = String(text ?? '')
  if (!source) return null
  const at = Math.min(Math.max(offset, 0), source.length)
  const found = []
  if (typeof Intl !== 'undefined' && Intl.Segmenter) {
    for (const part of new Intl.Segmenter(undefined, { granularity: 'word' }).segment(source)) {
      if (part.isWordLike) found.push({ start: part.index, end: part.index + part.segment.length })
    }
  } else {
    for (const match of source.matchAll(WORD)) found.push({ start: match.index, end: match.index + match[0].length })
  }
  const hit = found.find((word) => at >= word.start && at <= word.end)
  return hit ? { ...hit, text: source.slice(hit.start, hit.end) } : null
}

// The word under a pointer, as a Range over it, or null when the pointer is not on a word (a
// margin, a gap between cells, the empty end of a line).
export function wordAtPoint(x, y, doc = document) {
  let node = null
  let offset = 0
  if (doc.caretPositionFromPoint) {
    const position = doc.caretPositionFromPoint(x, y)
    node = position?.offsetNode ?? null
    offset = position?.offset ?? 0
  } else if (doc.caretRangeFromPoint) {
    const caret = doc.caretRangeFromPoint(x, y)
    node = caret?.startContainer ?? null
    offset = caret?.startOffset ?? 0
  }
  if (!node || node.nodeType !== 3) return null
  const word = wordAround(node.textContent, offset)
  if (!word) return null
  const range = doc.createRange()
  range.setStart(node, word.start)
  range.setEnd(node, word.end)
  const onIt = Array.from(range.getClientRects()).some(
    (box) => x >= box.left - 1 && x <= box.right + 1 && y >= box.top - 1 && y <= box.bottom + 1,
  )
  return onIt ? { text: word.text, range } : null
}
