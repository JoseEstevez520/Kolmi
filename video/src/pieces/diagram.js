import { z } from 'zod'

// Boxes and arrows for a process or a system. The engine places the boxes in layers (a node sits one
// layer after the last node that points to it), left to right in a wide region and top to bottom in a
// narrow one, and joins them with arrows. Written from scratch: a layered layout is short, and a
// library such as dagre or elkjs would add far more code than a video of eight boxes needs; elastic-ui's
// Diagram is a Vue web component and cannot be drawn on this stage.
const LIMITS = { nodes: [2, 8], links: 10, id: 12, label: 14, link: 12 }
const MONO = 18.6
const GAP = 78
const H = 72

function layers(nodes, links) {
  const ids = nodes.map((n) => n[0])
  const incoming = new Map(ids.map((id) => [id, []]))
  for (const [a, b] of links) if (incoming.has(b) && ids.includes(a)) incoming.get(b).push(a)
  const layer = new Map()
  const visit = (id, trail) => {
    if (layer.has(id)) return layer.get(id)
    if (trail.has(id)) return 0 // a cycle: check() reports it
    trail.add(id)
    const d = incoming.get(id).length ? 1 + Math.max(...incoming.get(id).map((p) => visit(p, trail))) : 0
    trail.delete(id)
    layer.set(id, d)
    return d
  }
  ids.forEach((id) => visit(id, new Set()))
  return layer
}

function arrowhead(name, from, to, x, y) {
  const deg = (Math.atan2(to[1] - from[1], to[0] - from[0]) * 180) / Math.PI
  const svg = `<svg width="22" height="22" viewBox="-11 -11 22 22"><polygon points="11,0 -7,-7 -7,7" transform="rotate(${deg.toFixed(1)})" fill="var(--v-line)"/></svg>`
  return { k: '', e: null, x: x - 11, y: y - 11, w: 22, h: 22, html: svg, t: '', c: 'arrowhead' }
}

export default {
  description: `Boxes and arrows, placed by the engine: nodes [id, label] (2 to ${LIMITS.nodes[1]}; label at most ${LIMITS.label} characters) and links [from, to, label?] (at most ${LIMITS.links}, no cycles). Element ids "name.<id>" light a node.`,
  props: () => z.object({ nodes: z.array(z.array(z.string())), links: z.array(z.array(z.string())) }),
  layout(name, { nodes = [], links = [] }, y, B = { x: 1085, w: 780 }) {
    const layer = layers(nodes, links)
    const horizontal = B.w > 900
    const count = Math.max(0, ...layer.values()) + 1
    const rows = Array.from({ length: count }, () => [])
    for (const n of nodes) rows[layer.get(n[0])].push(n)
    const width = (n) => Math.max(120, Math.round(MONO * n[1].length + 36))
    const pos = new Map()
    const prims = []
    let total, height
    if (horizontal) {
      // layers are columns: each as wide as its widest node, centred vertically against the tallest column
      const colW = rows.map((r) => Math.max(0, ...r.map(width)))
      const used = colW.reduce((a, b) => a + b, 0)
      const gap = Math.min(220, Math.max(GAP, ((B.w - used) / Math.max(1, count - 1)) * 0.7))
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
      prims.push({ k: `${name}.${n[0]}`, e: `${name}.${n[0]}`, x: p.x, y: p.y, w: p.w, h: H, t: n[1], c: 'pill mono center' })
    }
    for (const [a, b, label] of links) {
      const pa = pos.get(a), pb = pos.get(b)
      if (!pa || !pb) continue
      const from = horizontal ? [pa.x + pa.w, pa.y + H / 2] : [pa.x + pa.w / 2, pa.y + H]
      const to = horizontal ? [pb.x, pb.y + H / 2] : [pb.x + pb.w / 2, pb.y]
      const dx = to[0] - from[0], dy = to[1] - from[1], len = Math.hypot(dx, dy) || 1
      const end = [to[0] - (dx / len) * 6, to[1] - (dy / len) * 6]
      prims.push({ k: `${name}.l.${a}-${b}`, e: null, l: [from[0], from[1], end[0], end[1]], c: '' })
      prims.push({ ...arrowhead(name, [a, b], [dx, dy], ...end), k: `${name}.head.${a}-${b}` })
      if (label) prims.push({ k: `${name}.t.${a}-${b}`, e: null, x: (from[0] + to[0]) / 2 - 60, y: (from[1] + to[1]) / 2 - (horizontal ? 44 : 18), w: 120, h: 36, t: label, c: 'text center small muted' })
    }
    return { prims, height, width: total }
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
      if (n[1].length > LIMITS.label) add(where, `Diagram: the label "${n[1]}" is ${n[1].length} characters; at most ${LIMITS.label}`)
    }
    for (const l of links) {
      if (!Array.isArray(l) || l.length < 2) { add(where, 'Diagram: every link is [from, to, label?]'); continue }
      for (const end of l.slice(0, 2)) if (!ids.has(end)) add(where, `Diagram: a link names "${end}", which is not a node`)
      if (l[2] && l[2].length > LIMITS.link) add(where, `Diagram: a link label is ${l[2].length} characters; at most ${LIMITS.link}`)
    }
    // a cycle: a node reachable from itself
    const next = new Map([...ids].map((id) => [id, []]))
    for (const [a, b] of links) if (next.has(a) && next.has(b)) next.get(a).push(b)
    const state = new Map()
    const dfs = (id, path) => {
      if (state.get(id) === 1) { add(where, `Diagram: a loop (${[...path, id].slice(path.indexOf(id)).join(' → ')}); draw a loop as separate nodes`); return true }
      if (state.get(id) === 2) return false
      state.set(id, 1)
      for (const m of next.get(id)) if (dfs(m, [...path, id])) return true
      state.set(id, 2)
      return false
    }
    for (const id of ids) if (dfs(id, [])) break
  },
  example: `root = Video("De la petición a la respuesta", [s])
s = Screen("Cómo viaja una petición", [b1, b2, b3])
flow = Diagram([["nav", "Navegador"], ["srv", "Servidor"], ["db", "Base de datos"]], [["nav", "srv", "petición"], ["srv", "db", "consulta"]])
b1 = Beat("Una petición sale del navegador hacia el servidor.", [flow])
b2 = Beat("El servidor pregunta a la base de datos.", [], 0, {"srv": "solid", "db": "solid"})
b3 = Beat("Y la respuesta vuelve por el mismo camino.", [], 0, {"nav": "solid"})`,
}
