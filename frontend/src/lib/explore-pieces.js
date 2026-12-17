// Turning a click target in a generated Explore view into a piece: the finest useful grain the
// catalogue marks, or the top-level block when nothing finer applies. Both the click handler in
// ExploreViewBody and the right-click menu in ExploreView use the same rules.

export const GRAIN_ICONS = {
  block: 'layers',
  paragraph: 'file-text',
  'list-item': 'list-checks',
  heading: 'heading',
  cell: 'table',
  head: 'table',
  row: 'table',
  item: 'layers',
  term: 'book',
  step: 'list-checks',
  entry: 'terminal',
  node: 'network',
  arrow: 'route',
  card: 'layers',
  logo: 'layers',
  message: 'message',
  diagram: 'image',
  figure: 'image',
  bar: 'chart',
  point: 'chart',
  position: 'chart',
  text: 'pencil',
  concept: 'lightbulb',
  related: 'lightbulb',
}

export function cleanText(value, max = 1600) {
  return String(value ?? '')
    .replace(/\s+/g, ' ')
    .trim()
    .slice(0, max)
}

function labelOf(text, fallback = '') {
  const clean = cleanText(text, 80)
  return clean.length > 60 ? `${clean.slice(0, 57)}…` : clean || fallback
}

function elementOf(node) {
  if (!node) return null
  if (node instanceof Element) return node
  return node.parentElement ?? null
}

export function blockOf(node) {
  const el = elementOf(node)
  return el ? el.closest('[data-explore-piece]') : null
}

export function blockLabel(block) {
  if (!block) return ''
  const heading = block.querySelector('h1, h2, h3, h4, h5, h6')
  if (heading?.textContent?.trim()) return labelOf(heading.textContent)
  return labelOf(block.textContent, block.getAttribute('data-explore-piece') || '')
}

export function makePiece({ ref, kind = 'block', grain = 'block', locator = '', label = '', text = '', href = '', icon = '', element = null }) {
  const cleanLocator = String(locator || '')
  const cleanLabel = labelOf(label || text || cleanLocator)
  return {
    kind,
    grain: grain || 'block',
    ref: String(ref || ''),
    locator: cleanLocator,
    label: cleanLabel,
    text: cleanText(text || label || cleanLocator),
    icon: icon || GRAIN_ICONS[grain] || (kind === 'related' ? 'lightbulb' : 'layers'),
    ...(href ? { href } : {}),
    ...(element ? { element } : {}),
  }
}

function pieceFromChartMark(mark, ref) {
  const grain = mark.getAttribute('data-chart-part') || 'point'
  const locator = mark.getAttribute('data-chart-locator') || ''
  const label = mark.getAttribute('data-chart-label') || ''
  const text = mark.getAttribute('data-chart-text') || label
  return makePiece({ ref, kind: 'block', grain, locator, label, text, element: mark })
}

function pieceFromTerminalEntry(row, block, ref) {
  const index = row.getAttribute('data-terminal-entry') || '0'
  const rows = block.querySelectorAll(`[data-terminal-entry="${index}"]`)
  const text = cleanText(
    Array.from(rows)
      .map((el) => el.textContent || '')
      .join(' '),
  )
  return makePiece({
    ref,
    kind: 'block',
    grain: 'entry',
    locator: `entry:${index}`,
    label: labelOf(text, `entry ${Number(index) + 1}`),
    text,
    element: row,
  })
}

// The piece under a DOM target. Explicit parts win (the innermost one), then engine marks
// (chart bars/points, terminal lines), then Markdown paragraphs/list items, then the block.
export function pieceFromElement(target) {
  const block = blockOf(target)
  if (!block) return null
  const ref = block.getAttribute('data-explore-piece')
  if (!ref) return null

  const chartMark = target.closest('[data-chart-part]')
  if (chartMark && block.contains(chartMark)) return pieceFromChartMark(chartMark, ref)

  const terminalRow = target.closest('[data-terminal-entry]')
  if (terminalRow && block.contains(terminalRow)) return pieceFromTerminalEntry(terminalRow, block, ref)

  const agentPart = target.closest('[data-agent-part]')
  if (agentPart && block.contains(agentPart)) {
    const key = agentPart.getAttribute('data-agent-part') || 'event'
    const text = cleanText(agentPart.textContent)
    return makePiece({
      ref,
      kind: 'block',
      grain: 'event',
      locator: `agent:${key}`,
      label: labelOf(text, key),
      text,
      element: agentPart,
    })
  }

  const part = target.closest('[data-explore-part]')
  if (part && block.contains(part)) {
    const grain = part.getAttribute('data-explore-part') || 'block'
    const locator = part.getAttribute('data-explore-locator') || ''
    const label = part.getAttribute('data-explore-label') || ''
    const text = part.getAttribute('data-explore-text') || part.textContent || ''
    const href =
      part.getAttribute('data-explore-href') ||
      part.getAttribute('href') ||
      part.querySelector?.('a[href]')?.getAttribute('href') ||
      ''
    return makePiece({ ref, kind: 'block', grain, locator, label, text, href, element: part })
  }

  const li = target.closest('li')
  if (li && block.contains(li)) {
    const items = Array.from(block.querySelectorAll('li'))
    const index = Math.max(0, items.indexOf(li))
    return makePiece({
      ref,
      kind: 'block',
      grain: 'list-item',
      locator: `li:${index}`,
      label: labelOf(li.textContent, `item ${index + 1}`),
      text: li.textContent || '',
      element: li,
    })
  }

  const p = target.closest('p')
  if (p && block.contains(p) && !p.closest('[data-explore-part]')) {
    const paragraphs = Array.from(block.querySelectorAll('p'))
    const index = Math.max(0, paragraphs.indexOf(p))
    return makePiece({
      ref,
      kind: 'block',
      grain: 'paragraph',
      locator: `p:${index}`,
      label: labelOf(p.textContent, `paragraph ${index + 1}`),
      text: p.textContent || '',
      element: p,
    })
  }

  return makePiece({
    ref,
    kind: 'block',
    grain: 'block',
    locator: '',
    label: blockLabel(block),
    text: block.textContent || '',
    element: block,
  })
}

// The parts whose label is a name worth a Curio card (a cell, a chart mark, a diagram node). A
// paragraph, a message or a whole block is not: there, only a word is.
export const NAMED_GRAINS = new Set([
  'cell',
  'head',
  'term',
  'item',
  'step',
  'node',
  'arrow',
  'logo',
  'bar',
  'point',
  'position',
])

// What a click on a piece asks Curio about: its own label, read in the text of its block.
export function curioFromPiece(piece, element = piece?.element) {
  if (!piece || !NAMED_GRAINS.has(piece.grain)) return null
  const text = cleanText(piece.label || piece.text, 80)
  const block = blockOf(element)
  if (!text) return null
  return { text, context: cleanText(block?.textContent || piece.text), anchor: element }
}

export function pieceFromRange(range, rawText = '') {
  const text = cleanText(rawText || range?.toString?.() || '')
  if (!text) return null
  const block = blockOf(range?.startContainer)
  if (!block) return null
  const ref = block.getAttribute('data-explore-piece')
  if (!ref) return null
  return {
    ...makePiece({
      ref,
      kind: 'span',
      grain: 'text',
      locator: '',
      label: labelOf(text),
      text,
      element: block,
      icon: 'pencil',
    }),
    range: range?.cloneRange?.() ?? null,
  }
}

export function pieceFromSelection(selection) {
  const range = selection?.rangeCount ? selection.getRangeAt(0) : null
  return pieceFromRange(range, selection?.toString?.() || '')
}

export function stripPiece(piece) {
  if (!piece) return undefined
  const out = { kind: piece.kind, ref: piece.ref, text: piece.text }
  if (piece.kind === 'related') return out
  if (piece.grain && piece.grain !== 'block') out.grain = piece.grain
  if (piece.locator) out.locator = piece.locator
  if (piece.label) out.label = piece.label
  return out
}

export function pieceKey(piece) {
  if (!piece) return ''
  return `${piece.ref || ''}|${piece.grain || 'block'}|${piece.locator || ''}`
}

// Which gestures make sense for a piece. Related cards and concepts open their own branch; they
// don't rewrite a statement of the current view. A concept is explored through Curio or a deeper
// view, not rewritten as a block.
export function gesturesFor(piece) {
  if (!piece) return []
  const grain = piece.grain || 'block'
  if (piece.kind === 'related') return ['deeper', 'beside']
  if (grain === 'concept') return ['deeper', 'beside', 'compare']
  const all = ['deeper', 'beside', 'compare', 'what_if', 'rewrite', 'known']
  return all
}
