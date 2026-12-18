import { ICON_NAMES, ICON_SVG } from './icons.generated.js'

export { ICON_NAMES }

/** The inline SVG of an allowed icon (inherits the piece's ink), or '' for any other name. */
export const iconSvg = (name) =>
  ICON_SVG[name] ? `<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">${ICON_SVG[name]}</svg>` : ''

/** The error a model reads for a name outside the list: the nearest valid names, never a guess. */
export function checkIcon(name, where, add, piece) {
  if (name === undefined || name === '' || ICON_SVG[name]) return
  const near = ICON_NAMES.filter((n) => n.includes(name) || name.includes(n) || n[0] === name[0]).slice(0, 6)
  add(where, `${piece}: "${name}" is not an icon you may use. Use one of: ${(near.length ? near : ICON_NAMES.slice(0, 12)).join(', ')} (full list in the catalogue), or leave the icon out`)
}
