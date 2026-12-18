import { z } from 'zod'

// Bars or a line from data. Written from scratch: elastic-ui's Chart is a Vue web component that cannot
// be drawn on this stage; the maths Plot piece is the pattern for a traced line. Bars carry `grow` (they
// rise from their base), value labels carry `count` (they count up from zero), a line is an svg traced by
// the engine (`draw`). A chart that changes values between beats moves its bars and counts its numbers.
const LIMITS = { points: [2, 8], label: 10, title: 40, unit: 8 }
const AREA = 330 // px between the baseline and the top of the tallest bar
const MONO_SMALL = 14.4

function niceMax(value) {
  if (value <= 0) return 1
  const pow = 10 ** Math.floor(Math.log10(value))
  for (const m of [1, 2, 2.5, 5, 10]) if (value <= m * pow) return m * pow
  return 10 * pow
}

export default {
  description: `Bars or a line from data: Chart(kind, data, title?, unit?), kind "bars" or "line", data [label, number] pairs (${LIMITS.points[0]} to ${LIMITS.points[1]}; label at most ${LIMITS.label} characters, not negative), a short unit such as "%" or "kg". Ids "name.<label>" light a bar or point.`,
  props: () =>
    z.object({
      kind: z.enum(['bars', 'line']),
      data: z.array(z.array(z.union([z.string(), z.number()]))),
      title: z.string().optional(),
      unit: z.string().optional(),
    }),
  layout(name, { kind = 'bars', data: raw = [], title = '', unit = '' }, y, B = { x: 1085, w: 780 }) {
    const data = raw.map(([l, v]) => [String(l), v])
    const n = data.length
    const values = data.map((d) => Number(d[1]))
    const max = niceMax(Math.max(0, ...values.filter(Number.isFinite)))
    const prims = []
    let top = y
    if (title) {
      prims.push({ k: `${name}.title`, e: null, x: B.x, y: top, w: B.w, h: 50, t: title, c: 'text muted' })
      top += 62
    }
    const base = top + 60 + AREA // y of the baseline
    const slot = (B.w - 20) / Math.max(1, n)
    const cx = (i) => B.x + 10 + slot * i + slot / 2
    // a light grid: the baseline and half of the maximum
    prims.push({ k: `${name}.base`, e: null, l: [B.x, base, B.x + B.w, base], c: '' })
    prims.push({ k: `${name}.half`, e: null, l: [B.x, base - AREA / 2, B.x + B.w, base - AREA / 2], c: '' })
    const sep = /^[A-Za-zÀ-ÿ]/.test(unit) ? ' ' : '' // a word is set apart from the figure ("8 helados"), a symbol is not ("8%")
    const label = (v) => `${Number.isInteger(v) ? v : v.toFixed(1)}${sep}${unit}`
    if (kind === 'bars') {
      const bw = Math.min(120, slot - 24)
      data.forEach(([l], i) => {
        const h = Math.max(2, (values[i] / max) * AREA)
        const id = `${name}#${l}`
        prims.push({ k: id, e: `${name}.${l}`, x: cx(i) - bw / 2, y: base - h, w: bw, h, t: '', c: 'box grow' })
        prims.push({ k: `${id}.v`, e: `${name}.${l}`, x: cx(i) - slot / 2, y: base - h - 52, w: slot, h: 46, t: label(values[i]), c: 'text center count bare' })
        prims.push({ k: `${id}.t`, e: `${name}.${l}`, x: cx(i) - slot / 2, y: base + 10, w: slot, h: 40, t: l, c: 'text center small muted bare' })
      })
    } else {
      const px = (i) => cx(i)
      const py = (v) => base - (v / max) * AREA
      const path = values.map((v, i) => `${i ? 'L' : 'M'}${px(i).toFixed(1)},${py(v).toFixed(1)}`).join(' ')
      const svg = `<svg width="${B.w}" height="${AREA + 140}" viewBox="${B.x} ${base - AREA - 70} ${B.w} ${AREA + 140}" overflow="visible"><path d="${path}" fill="none" stroke="var(--v-accent)" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/></svg>`
      prims.push({ k: `${name}.line`, e: null, x: B.x, y: base - AREA - 70, w: B.w, h: AREA + 140, html: svg, t: title || 'chart', c: 'plot draw' })
      data.forEach(([l], i) => {
        const id = `${name}#${l}`
        prims.push({ k: id, e: `${name}.${l}`, x: px(i) - 14, y: py(values[i]) - 14, w: 28, h: 28, t: '', c: 'pill' })
        prims.push({ k: `${id}.v`, e: `${name}.${l}`, x: px(i) - slot / 2, y: py(values[i]) - 66, w: slot, h: 46, t: label(values[i]), c: 'text center count bare' })
        prims.push({ k: `${id}.t`, e: `${name}.${l}`, x: px(i) - slot / 2, y: base + 10, w: slot, h: 40, t: l, c: 'text center small muted bare' })
      })
    }
    void MONO_SMALL
    return { prims, height: base + 56 - y }
  },
  check(props, where, add) {
    const data = (props.data ?? []).map((d) => (Array.isArray(d) ? d.map(String) : d))
    if (data.length < LIMITS.points[0] || data.length > LIMITS.points[1]) add(where, `Chart: ${data.length} points; between ${LIMITS.points[0]} and ${LIMITS.points[1]}`)
    const seen = new Set()
    data.forEach((d, i) => {
      if (!Array.isArray(d) || d.length < 2) return add(where, `Chart: point ${i + 1} is [label, number]`)
      if (!Number.isFinite(Number(d[1])) || Number(d[1]) < 0) add(where, `Chart: "${d[1]}" is not a number of zero or more`)
      if (d[0].length > LIMITS.label) add(where, `Chart: the label "${d[0]}" is ${d[0].length} characters; at most ${LIMITS.label}`)
      if (seen.has(d[0])) add(where, `Chart: the label "${d[0]}" is used twice`)
      seen.add(d[0])
    })
    if ((props.title ?? '').length > LIMITS.title) add(where, `Chart: the title is ${props.title.length} characters; at most ${LIMITS.title}`)
    if ((props.unit ?? '').length > LIMITS.unit) add(where, `Chart: the unit is longer than ${LIMITS.unit} characters`)
  },
  example: `root = Video("Ventas por trimestre", [s])
s = Screen("Ventas", [b1, b2, b3])
bars = Chart("bars", [["T1", "120"], ["T2", "180"], ["T3", "150"], ["T4", "240"]], "Miles de euros", "k")
b1 = Beat("Las ventas por trimestre del último año.", [bars])
b2 = Beat("El segundo trimestre subió con fuerza.", [], 0, {"T2": "solid"})
b3 = Beat("Y el cuarto fue el mejor del año.", [], 0, {"T4": "solid"})`,
}
