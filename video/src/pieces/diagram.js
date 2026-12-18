import { z } from 'zod'
import { checkIcon, iconSvg } from '../engine/icons.js'
import { codey } from '../engine/codey.js'

// Boxes and arrows for a process or a system. The engine places the boxes in layers (a node sits one
// layer after the last node that points to it), left to right in a wide region and top to bottom in a
// narrow one, and joins them with arrows. Written from scratch: a layered layout is short, and a
// library such as dagre or elkjs would add far more code than a video of eight boxes needs; elastic-ui's
// Diagram is a Vue web component and cannot be drawn on this stage.
const LIMITS = { nodes: [2, 8], links: 10, id: 12, label: 14, link: 14 }
const MONO = 18.6
const GAP = 78
const H = 72

// Layers by longest path from the first node on. A link that closes a loop (found walking the links in the
// order they were written) is set aside for layering and drawn as a way back.
function layers(nodes, links) {
  const ids = nodes.map((n) => n[0])
  const out = new Map(ids.map((id) => [id, []]))
  for (const [a, b] of links) if (out.has(a) && out.has(b)) out.get(a).push(b)
  const state = new Map()
  const back = new Set()
  const walk = (id) => {
    state.set(id, 1)
    for (const t of out.get(id)) {
      if (state.get(t) === 1) back.add(`${id}>${t}`)
      else if (!state.get(t)) walk(t)
    }
    state.set(id, 2)
  }
  ids.forEach((id) => { if (!state.get(id)) walk(id) })
  const incoming = new Map(ids.map((id) => [id, []]))
  for (const [a, b] of links) if (incoming.has(b) && incoming.has(a) && !back.has(`${a}>${b}`)) incoming.get(b).push(a)
  const layer = new Map()
  const depth = (id) => {
    if (!layer.has(id)) layer.set(id, incoming.get(id).length ? 1 + Math.max(...incoming.get(id).map(depth)) : 0)
    return layer.get(id)
  }
  ids.forEach(depth)
  layer.back = back
  return layer
}

function arrowhead(name, from, to, x, y) {
  const deg = (Math.atan2(to[1] - from[1], to[0] - from[0]) * 180) / Math.PI
  const svg = `<svg width="22" height="22" viewBox="-11 -11 22 22"><polygon points="11,0 -7,-7 -7,7" transform="rotate(${deg.toFixed(1)})" fill="var(--v-line)"/></svg>`
  return { k: '', e: null, x: x - 11, y: y - 11, w: 22, h: 22, html: svg, t: '', c: 'arrowhead' }
}

// A label's box is as wide as its text (at the small size), never a fixed 210 px, so two labels side by side do not overlap by their boxes.
const labelW = (t) => Math.min(210, Math.round(String(t).length * 15 + 24))

export default {
  description: `Boxes and arrows, placed by the engine: nodes [id, label, icon?] (2 to ${LIMITS.nodes[1]}; label at most ${LIMITS.label} characters; icon optional, a name from the icon list) and links [from, to, label?] (at most ${LIMITS.links}, loops allowed). Element ids "name.<id>" light a node.`,
  props: () => z.object({ nodes: z.array(z.array(z.string())), links: z.array(z.array(z.string())) }),
  layout(name, { nodes = [], links = [] }, y, B = { x: 1085, w: 780 }) {
    const layer = layers(nodes, links)
    const count = Math.max(0, ...layer.values()) + 1
    // A short chain (up to three layers) is a column, whatever the room: the direction must not change with the scale the engine picks,
    // or a diagram would turn from a column into a row when something else joins the screen. A longer one is a row when it has the width.
    // The engine may also ask for a column (B.stack) when that lets the diagram scale up.
    const horizontal = !B.stack && count > 3 && B.w > 900
    const rows = Array.from({ length: count }, () => [])
    for (const n of nodes) rows[layer.get(n[0])].push(n)
    const width = (n) => Math.max(120, Math.round(MONO * n[1].length + 36 + (iconSvg(n[2]) ? 46 : 0)))
    const pos = new Map()
    const prims = []
    let total, height
    if (horizontal) {
      // layers are columns: each as wide as its widest node, centred vertically against the tallest column
      const colW = rows.map((r) => Math.max(0, ...r.map(width)))
      const used = colW.reduce((a, b) => a + b, 0)
      // The gap holds the arrow's label above the line, so it grows with the longest label.
      const longest = Math.max(0, ...links.map((l) => (l[2] ?? '').length))
      const need = Math.max(GAP, Math.round(longest * 14.4 + 24))
      const gap = Math.min(260, Math.max(need, ((B.w - used) / Math.max(1, count - 1)) * 0.7))
      total = used + gap * (count - 1)
      const tallest = Math.max(...rows.map((r) => r.length))
      height = tallest * H + (tallest - 1) * 36
      let x = B.x + Math.max(0, (B.w - total) / 2)
      rows.forEach((r, c) => {
        const colH = r.length * H + (r.length - 1) * 36
        r.forEach((n, i) => pos.set(n[0], { x: x + (colW[c] - width(n)) / 2, y: y + (height - colH) / 2 + i * (H + 36), w: width(n) }))
        x += colW[c] + gap
      })
    } else {
      // layers are rows, top to bottom; the nodes of a row sit side by side, centred
      const rowW = rows.map((r) => r.reduce((a, n) => a + width(n), 0) + 36 * Math.max(0, r.length - 1))
      total = Math.max(...rowW)
      height = count * H + (count - 1) * GAP
      rows.forEach((r, c) => {
        let x = B.x + Math.max(0, (B.w - rowW[c]) / 2)
        r.forEach((n) => {
          pos.set(n[0], { x, y: y + c * (H + GAP), w: width(n) })
          x += width(n) + 36
        })
      })
    }
    for (const n of nodes) {
      const p = pos.get(n[0])
      prims.push({ k: `${name}.${n[0]}`, e: `${name}.${n[0]}`, x: p.x, y: p.y, w: p.w, h: H, t: n[1], html: iconSvg(n[2]) ? `${iconSvg(n[2])}<span>${n[1].replace(/&/g, '&amp;').replace(/</g, '&lt;')}</span>` : undefined, c: `pill${codey(n[1])} center` })
    }
    let back = false
    const loops = []
    let loopRight = 0
    const longestForward = Math.max(0, ...links.filter(([a, b]) => !layer.back.has(`${a}>${b}`) && layer.get(b) > layer.get(a)).map((l) => (l[2] ? labelW(l[2]) : 0)))
    const labelled = new Set() // two links into one node with the same label would print it twice on top of each other
    for (const [a, b, label] of links) {
      const pa = pos.get(a), pb = pos.get(b)
      if (!pa || !pb) continue
      const forward = !layer.back.has(`${a}>${b}`) && layer.get(b) > layer.get(a)
      if (forward) {
        const from = horizontal ? [pa.x + pa.w, pa.y + H / 2] : [pa.x + pa.w / 2, pa.y + H]
        const to = horizontal ? [pb.x, pb.y + H / 2] : [pb.x + pb.w / 2, pb.y]
        const dx = to[0] - from[0], dy = to[1] - from[1], len = Math.hypot(dx, dy) || 1
        const end = [to[0] - (dx / len) * 6, to[1] - (dy / len) * 6]
        prims.push({ k: `${name}.l.${a}-${b}`, e: null, l: [from[0], from[1], end[0], end[1]], c: '' })
        prims.push({ ...arrowhead(name, [a, b], [dx, dy], ...end), k: `${name}.head.${a}-${b}` })
        // The same word on two links into one node, or out of one node, is said once.
        if (label && !labelled.has(`>${b}:${label}`) && !labelled.has(`<${a}:${label}`) && labelled.add(`>${b}:${label}`) && labelled.add(`<${a}:${label}`)) {
          const w = labelW(label)
          prims.push(horizontal ? { k: `${name}.t.${a}-${b}`, e: null, x: (from[0] + to[0]) / 2 - w / 2, y: (from[1] + to[1]) / 2 - 44, w, h: 36, t: label, c: 'text center small muted' } : { k: `${name}.t.${a}-${b}`, e: null, x: (from[0] + to[0]) / 2 + 16, y: (from[1] + to[1]) / 2 - 18, w, h: 36, t: label, c: 'text small muted' })
        }
        continue
      }
      // A link that goes back (or sideways) loops round the boxes in three straight segments, so a cycle is drawn, not refused.
      // Loops that would share a stretch are drawn one below (or beside) the other, and a loop's label sits clear of the line.
      back = true
      const lo = Math.min(pa.x, pb.x), hi = Math.max(pa.x + pa.w, pb.x + pb.w)
      const level = loops.filter((l) => l.lo < hi && lo < l.hi).length
      loops.push({ lo, hi })
      const drop = 48 + level * 44
      const base = Math.max(pa.x + pa.w, pb.x + pb.w) + 56 + longestForward + level * 100
      const P = horizontal
        ? [[pa.x + pa.w / 2, pa.y + H], [pa.x + pa.w / 2, pa.y + H + drop], [pb.x + pb.w / 2, pb.y + H + drop], [pb.x + pb.w / 2, pb.y + H + 6]]
        : [[pa.x + pa.w, pa.y + H / 2], [base, pa.y + H / 2], [base, pb.y + H / 2], [pb.x + pb.w + 6, pb.y + H / 2]]
      for (let i = 0; i < 3; i++) prims.push({ k: `${name}.l.${a}-${b}.${i}`, e: null, l: [...P[i], ...P[i + 1]], c: '' })
      prims.push({ ...arrowhead(name, [a, b], [P[3][0] - P[2][0], P[3][1] - P[2][1]], ...P[3]), k: `${name}.head.${a}-${b}` })
      if (label) {
        const w = labelW(label)
        prims.push(horizontal
          ? { k: `${name}.t.${a}-${b}`, e: null, x: (P[1][0] + P[2][0]) / 2 - w / 2, y: P[1][1] + 6, w, h: 36, t: label, c: 'text center small muted' }
          : { k: `${name}.t.${a}-${b}`, e: null, x: base + 12, y: (P[1][1] + P[2][1]) / 2 - 18, w, h: 36, t: label, c: 'text small muted' })
        if (!horizontal) loopRight = Math.max(loopRight, base + 12 + w)
      }
    }
    if (back && horizontal) height += 100
    return { prims, height, width: horizontal ? total : Math.max(total, loopRight - B.x) }
  },
  check(props, where, add) {
    const nodes = props.nodes ?? [], links = props.links ?? []
    if (nodes.length < LIMITS.nodes[0] || nodes.length > LIMITS.nodes[1]) add(where, `Diagram: ${nodes.length} nodes; between ${LIMITS.nodes[0]} and ${LIMITS.nodes[1]}`)
    if (links.length > LIMITS.links) add(where, `Diagram: ${links.length} links; at most ${LIMITS.links}`)
    const ids = new Set()
    for (const n of nodes) {
      if (!Array.isArray(n) || n.length < 2) { add(where, 'Diagram: every node is an [id, label] pair'); continue }
      if (ids.has(n[0])) add(where, `Diagram: the node id "${n[0]}" is used twice`)
      ids.add(n[0])
      checkIcon(n[2], where, add, 'Diagram')
      if (n[1].length > LIMITS.label) add(where, `Diagram: the label "${n[1]}" is ${n[1].length} characters; at most ${LIMITS.label}`)
    }
    for (const l of links) {
      if (!Array.isArray(l) || l.length < 2) { add(where, 'Diagram: every link is [from, to, label?]'); continue }
      for (const end of l.slice(0, 2)) if (!ids.has(end)) add(where, `Diagram: a link names "${end}", which is not a node`)
      if (l[2] && l[2].length > LIMITS.link) add(where, `Diagram: a link label is ${l[2].length} characters; at most ${LIMITS.link}`)
    }
    // (a loop is drawn: a link that goes back runs under or beside the boxes)
  },
  example: `root = Video("De la petición a la respuesta", [s])
s = Screen("Cómo viaja una petición", [b1, b2, b3])
flow = Diagram([["nav", "Navegador"], ["srv", "Servidor"], ["db", "Base de datos"]], [["nav", "srv", "petición"], ["srv", "db", "consulta"]])
b1 = Beat("Una petición sale del navegador hacia el servidor.", [flow])
b2 = Beat("El servidor pregunta a la base de datos.", [], 0, {"srv": "solid", "db": "solid"})
b3 = Beat("Y la respuesta vuelve por el mismo camino.", [], 0, {"nav": "solid"})`,
}
