// Explore's sources: the provider behind a Monid result, the tooltip line, and the small set of
// remote images a view is allowed to draw (only `https` URLs listed in its own `sources[].image`).

export function sourceProvider(source) {
  if (source?.provider) return String(source.provider)
  const via = String(source?.via || '')
  const [gateway, provider] = via.split('/')
  return gateway === 'monid' && provider ? provider : ''
}

export function sourceViaLabel(source) {
  const provider = sourceProvider(source)
  return provider ? `via Monid · ${provider}` : 'via Monid'
}

export function sourceTooltip(source) {
  if (!source) return ''
  return [source.title, source.snippet, sourceViaLabel(source)].filter(Boolean).join(' · ')
}

// A link target that comes from a source or a model: only explicit http(s), never a script or
// data URL. Relative paths are not link targets here.
export function safeLinkUrl(value) {
  if (typeof value !== 'string') return null
  const trimmed = value.trim()
  if (!trimmed) return null
  let url
  try {
    url = new URL(trimmed)
  } catch {
    return null
  }
  return url.protocol === 'http:' || url.protocol === 'https:' ? url.href : null
}

export function normalizeImageUrl(value) {
  if (typeof value !== 'string') return null
  const trimmed = value.trim()
  if (!trimmed) return null
  let url
  try {
    url = new URL(trimmed)
  } catch {
    return null
  }
  return url.protocol === 'https:' ? url.href : null
}

export function allowedSourceImages(sources) {
  const allowed = new Set()
  for (const source of Array.isArray(sources) ? sources : []) {
    const image = normalizeImageUrl(source?.image)
    if (image) allowed.add(image)
  }
  return allowed
}

// The image URL to draw, or null. With an allowed set (an Explore view) the URL must be one of
// that view's sources; without one (a page or a chat answer) any https URL is allowed.
export function allowedImageUrl(value, allowed = null) {
  const image = normalizeImageUrl(value)
  if (!image) return null
  if (allowed && !allowed.has(image)) return null
  return image
}
