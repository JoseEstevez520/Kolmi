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
