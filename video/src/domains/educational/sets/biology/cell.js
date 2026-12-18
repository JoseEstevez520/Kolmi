// Each entry anchors a leader in the same 760 × 600 viewBox as its artwork.
// The sign of the label height selects its side (negative on the left).
const animal = 'M52 302C55 111 210 22 365 37S708 88 708 274S592 563 378 564S48 496 52 302Z'
const plant = 'M118 33Q52 32 52 106L57 497Q58 568 136 566L641 557Q710 555 708 477L701 109Q700 40 632 39Z'
const bacteria = 'M213 144C-3 144 -8 456 213 456H466C675 456 675 144 466 144Z'
const shell = (d, width, transform = '') => `<path d="${d}" transform="${transform}" fill="none" stroke-width="${width}"/>`
const nucleus = (x, y) => `<g transform="translate(${x} ${y})"><ellipse rx="87" ry="81"/><circle cx="15" cy="-9" r="31" fill="var(--v-muted)" opacity=".55"/></g>`
const mitochondrion = (x, y) => `<g transform="translate(${x} ${y}) rotate(-22)">
  <path d="M-78 0C-76 -65 74 -44 78 1S30 25 0 34S-80 51 -78 0Z"/>
  <path fill="none" d="M-55 6Q-44 -52 -32 -3T-7 0T19 -5T47 -3"/></g>`
const dots = (points) => points.map(([x, y]) => `<circle cx="${x}" cy="${y}" r="7"/>`).join('')
const fluid = d => `<path d="${d}" stroke="none" fill-opacity=".26"/>`

export const cells = {
  animal: {
    membrane: [174, 84, -56, shell(animal, 10)],
    cytoplasm: [566, 125, 62, fluid(animal)],
    nucleus: [233, 262, -217, nucleus(320, 262)],
    mitochondria: [621, 198, 210, mitochondrion(554, 215)],
    ribosomes: [149, 354, -367, dots([[149,354],[178,344],[187,376],[217,361],[221,400],[157,393]])],
    reticulum: [436, 349, 374, `<path fill="none" stroke-width="12" d="M419 216Q459 353 307 364M450 232Q471 371 324 390M467 291Q471 399 363 411"/>`],
    golgi: [282, 470, -527, `<path fill="none" stroke-width="12" d="M284 451Q344 477 420 440M280 478Q340 504 429 464M300 512Q361 529 412 500"/>`],
    lysosome: [591, 434, 523, '<circle cx="558" cy="425" r="36"/>'],
  },
  plant: {
    wall: [55, 96, -49, shell(plant, 19)],
    membrane: [667, 81, 46, shell(plant, 6, 'translate(32 28) scale(.915 .905)')],
    cytoplasm: [162, 386, -365, fluid(plant)],
    nucleus: [145, 234, -209, nucleus(232, 234)],
    chloroplast: [611, 157, 184, `<g transform="translate(532 151) rotate(9)"><ellipse rx="84" ry="47"/>
      <path d="M-54 -12h22m-22 12h22m-22 12h22M-11 -12h22m-22 12h22m-22 12h22M32 -12h22m-22 12h22m-22 12h22"/></g>`],
    vacuole: [627, 353, 384, '<path d="M355 302C368 201 607 204 627 320S603 485 494 486S338 428 355 302Z"/>'],
    mitochondria: [157, 462, -530, mitochondrion(227, 441)],
  },
  bacteria: {
    wall: [117, 170, -126, shell(bacteria, 15)],
    membrane: [102, 377, -439, shell(bacteria, 6, 'translate(25 42) scale(.925 .86)')],
    dna: [209, 287, -282, '<path fill="none" stroke-width="9" d="M214 285C191 190 400 398 377 251S195 400 252 265S468 395 326 358S241 398 214 285Z"/>'],
    ribosomes: [508, 239, 158, dots([[508,239],[469,257],[447,218],[492,282],[432,306],[465,338],[520,331],[492,378]])],
    flagellum: [694, 367, 477, '<path fill="none" stroke-width="9" d="M624 300C683 275 649 411 715 353Q751 318 749 259"/>'],
  },
}

export function drawCell(name, { kind, parts = [] }, y, B = { x: 1085, w: 780 }) {
  const anatomy = cells[kind] ?? {}
  const height = B.h ?? 735
  const labels = new Map(parts.filter(Array.isArray))
  const width = Math.min(B.w * .31, Math.max(175, ...parts.map(([, t]) => (t?.length ?? 0) * 18 + 24)))
  const scale = Math.min((B.w - 2 * width - 32) / 760, height / 600)
  const x = B.x + (B.w - 760 * scale) / 2
  const top = y + (height - 600 * scale) / 2
  const prims = []
  for (const [id, [ax, ay, side, art]] of Object.entries(anatomy)) {
    const outline = id === (kind === 'animal' ? 'membrane' : 'wall')
    if (!outline && !labels.has(id)) continue
    const e = labels.has(id) ? `${name}.${id}` : null
    const k = `${name}.${id}`
    const html = `<svg width="100%" height="100%" viewBox="0 0 760 600" fill="currentColor" stroke="color-mix(in srgb,currentColor 45%,var(--v-muted))" stroke-width="5" stroke-linecap="round">${art}</svg>`
    prims.push({ k, e, x, y: top, w: 760 * scale, h: 600 * scale, html, t: '', c: 'plot part' })
    if (!e) continue
    const left = side < 0
    const edge = left ? x - 12 : x + 760 * scale + 12
    const cy = y + height * Math.abs(side) / 600
    prims.push({ k: k + '.line', e, l: [x + ax * scale, top + ay * scale, edge, cy], c: '' })
    prims.push({ k: k + '.label', e, x: left ? edge - width - 4 : edge + 4, y: cy - 24, w: width, h: 48, t: labels.get(id), c: 'text bare' + (left ? ' right' : '') })
  }
  return { prims, height }
}
