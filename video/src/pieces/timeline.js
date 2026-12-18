import { z } from 'zod'

// Milestones in order (history, phases of a project, the steps of a process, a day's schedule). Written
// from scratch: elastic-ui's Timeline is a Vue web component and cannot be drawn on this stage; the
// repo's own Tree/List pieces are the pattern. A row of milestones when there are four or fewer and the
// region is wide, a vertical line otherwise, so text never overflows.
const LIMITS = { items: [2, 6], id: 12, label: 18, detail: 28 }

export default {
  description: `Milestones in order: [id, label, detail?] items (2 to ${LIMITS.items[1]}; label at most ${LIMITS.label} characters, detail at most ${LIMITS.detail}). Element ids "name.<id>" light a whole milestone.`,
  props: () => z.object({ items: z.array(z.array(z.string())) }),
  layout(name, { items = [] }, y, B = { x: 1085, w: 780 }) {
    const n = items.length
    // A row needs every label to fit its slot; otherwise a vertical line, where text has the whole width.
    const pad0 = 130, slot0 = n > 1 ? Math.min(2 * pad0, (B.w - 2 * pad0) / (n - 1) - 24) : 2 * pad0
    const fits = items.every(([, label, detail]) => label.length <= Math.floor((slot0 - 12) / 18) && (!detail || detail.length <= Math.floor((slot0 - 12) / 14.4)))
    const horizontal = B.w > 900 && n <= 4 && fits
    const prims = []
    if (horizontal) {
      const pad = 130 // room for the first and last labels to sit inside the box
      const step = n > 1 ? (B.w - 2 * pad) / (n - 1) : 0
      const axis = y + 38
      prims.push({ k: `${name}.axis`, e: null, l: [B.x + pad + 16, axis, B.x + pad + step * (n - 1) - 16, axis], c: '' })
      items.forEach(([id, label, detail], i) => {
        const cx = B.x + pad + step * i
        const slot = Math.min(2 * pad, Math.max(120, step - 24))
        // One card behind the whole milestone takes the lit state, so a lit milestone is a single shape;
        // the dot and the texts only change their ink (nofill).
        prims.push({ k: `${name}.${id}.card`, e: `${name}.${id}`, x: cx - slot / 2 - 8, y: axis - 26, w: slot + 16, h: detail ? 176 : 124, t: '', c: 'card' })
        prims.push({ k: `${name}.${id}.dot`, e: `${name}.${id}`, x: cx - 16, y: axis - 16, w: 32, h: 32, t: '', c: 'pill round nofill' })
        prims.push({ k: `${name}.${id}.label`, e: `${name}.${id}`, x: cx - slot / 2, y: axis + 34, w: slot, h: 56, t: label, c: 'text center nofill' })
        if (detail) prims.push({ k: `${name}.${id}.detail`, e: `${name}.${id}`, x: cx - slot / 2, y: axis + 92, w: slot, h: 44, t: detail, c: 'text center small muted nofill' })
      })
      return { prims, height: 170 }
    }
    const pitch = 116
    prims.push({ k: `${name}.axis`, e: null, l: [B.x + 30, y + 44, B.x + 30, y + 12 + pitch * (n - 1)], c: '' })
    items.forEach(([id, label, detail], i) => {
      const top = y + i * pitch
      prims.push({ k: `${name}.${id}.card`, e: `${name}.${id}`, x: B.x, y: top - 6, w: B.w, h: detail ? 106 : 66, t: '', c: 'card' })
      prims.push({ k: `${name}.${id}.dot`, e: `${name}.${id}`, x: B.x + 14, y: top + 12, w: 32, h: 32, t: '', c: 'pill round nofill' })
      prims.push({ k: `${name}.${id}.label`, e: `${name}.${id}`, x: B.x + 70, y: top, w: B.w - 90, h: 56, t: label, c: 'text nofill' })
      if (detail) prims.push({ k: `${name}.${id}.detail`, e: `${name}.${id}`, x: B.x + 70, y: top + 54, w: B.w - 90, h: 44, t: detail, c: 'text small muted nofill' })
    })
    return { prims, height: pitch * (n - 1) + 106 }
  },
  check(props, where, add) {
    const items = props.items ?? []
    if (items.length < LIMITS.items[0] || items.length > LIMITS.items[1]) add(where, `Timeline: ${items.length} items; between ${LIMITS.items[0]} and ${LIMITS.items[1]}`)
    const seen = new Set()
    items.forEach((it, i) => {
      if (!Array.isArray(it) || it.length < 2) return add(where, `Timeline: item ${i + 1} is [id, label, detail?]`)
      const [id, label, detail] = it
      if (seen.has(id)) add(where, `Timeline: the id "${id}" is used twice`)
      seen.add(id)
      if (id.length > LIMITS.id) add(where, `Timeline: the id "${id}" is ${id.length} characters; at most ${LIMITS.id}`)
      if (label.length > LIMITS.label) add(where, `Timeline: a label is ${label.length} characters; at most ${LIMITS.label}`)
      if (detail && detail.length > LIMITS.detail) add(where, `Timeline: a detail is ${detail.length} characters; at most ${LIMITS.detail}`)
    })
  },
  example: `root = Video("El proyecto", [s])
s = Screen("Fases", [b1, b2, b3])
plan = Timeline([["idea", "Idea", "marzo"], ["proto", "Prueba", "mayo"], ["beta", "Beta", "julio"], ["fin", "Salida", "octubre"]])
b1 = Beat("El proyecto tiene cuatro fases.", [plan])
b2 = Beat("Primero se prueba la idea con un prototipo.", [], 0, {"proto": "solid"})
b3 = Beat("Y termina con la salida en octubre.", [], 0, {"fin": "solid"})`,
}
