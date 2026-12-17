// The stage's layout, as pure functions: a parsed video in, for every beat the list of primitives
// (a box, a line, a text) with a stable key, a box and a style class. No DOM and no coordinates from
// the model: the engine places everything. The browser draws and animates these lists
// (stage.js) and the validator runs the same functions to know, before any voice is paid for,
// whether a beat fits the frame (validate.js).
//
// Frame 1920x1080. Coordinates are in the stage layer, which sits 40 px below the frame's top.
// Left: the title (top) and the side piece (code). Right: the beat's pieces, stacked from the top.
// Bottom: the subtitle. Same grid as the reference this was modelled on.

export const FRAME = { w: 1920, h: 1080, layerTop: 40 }
export const COLUMN = { x: 1085, w: 780, top: 150, bottom: 940, gap: 22 }
export const SIDE = { x: 60, w: 1000, top: 200, pitch: 66, lineH: 58, maxColumns: 50 }

const MONO = 19 // px per character of the 31 px monospace
const box = (k, e, x, y, w, h, t = '', c = 'box') => ({ k, e, x, y, w, h, t, c })
const text = (k, e, x, y, t, c = '', w = COLUMN.w) => ({ k, e, x, y, w, h: 56, t, c: 'text ' + c })
// Lines are not elements a mark can light: only the boxes they join are.
const line = (k, e, x1, y1, x2, y2, c = '') => ({ k, e: null, l: [x1, y1, x2, y2], c })
const rowWidth = (n, w, gap) => n * w + (n - 1) * gap

/** The pieces: each takes (name, props, top) and returns { prims, height }. */
export const PIECES = {
  Cells(name, { items = [], label = '', index = true }, y) {
    const w = Math.max(90, MONO * Math.max(1, ...items.map((s) => String(s).length)) + 36)
    const prims = []
    let top = y
    if (label) {
      prims.push(text(`${name}.label`, `${name}.label`, COLUMN.x, top, label, 'muted small'))
      top += 44
    }
    items.forEach((v, i) => {
      const x = COLUMN.x + i * (w + 8)
      prims.push(box(`${name}.${i}`, `${name}.${i}`, x, top, w, 90, String(v), 'box mono center'))
      if (index) prims.push(box(`${name}.${i}i`, `${name}.${i}`, x, top + 94, w, 40, String(i), 'text muted center small'))
    })
    return { prims, height: top - y + 90 + (index ? 44 : 0), width: rowWidth(items.length, w, 8) }
  },

  Vars(name, { entries = [] }, y) {
    const prims = entries.flatMap(([n, v], i) => [
      box(`${name}.${n}n`, `${name}.${n}`, COLUMN.x, y + i * 92, 240, 68, n, 'text mono right muted'),
      box(`${name}.${n}`, `${name}.${n}`, COLUMN.x + 256, y + i * 92, 524, 68, v, 'box mono'),
    ])
    return { prims, height: entries.length * 92 - 24 }
  },

  Table(name, { title = '', rows = [] }, y) {
    const prims = [text(`${name}.title`, `${name}.title`, COLUMN.x, y, title, 'muted', COLUMN.w)]
    rows.forEach(([a, b], i) => {
      prims.push(box(`${name}.${a}k`, `${name}.${a}`, COLUMN.x, y + 66 + i * 76, 250, 66, a, 'box mono'))
      prims.push(box(`${name}.${a}`, `${name}.${a}`, COLUMN.x + 258, y + 66 + i * 76, 522, 66, b, 'box mono'))
    })
    return { prims, height: 66 + rows.length * 76 - 10 }
  },

  Tree(name, { nodes = [] }, y) {
    const by = new Map(nodes.map(([id, label, parent]) => [id, { id, label, parent: parent || null, kids: [] }]))
    for (const n of by.values()) if (n.parent && by.has(n.parent)) by.get(n.parent).kids.push(n)
    const roots = [...by.values()].filter((n) => !n.parent || !by.has(n.parent))
    const leaves = []
    const walk = (n, depth) => {
      n.depth = depth
      if (!n.kids.length) leaves.push(n)
      n.kids.forEach((k) => walk(k, depth + 1))
    }
    roots.forEach((r) => walk(r, 0))
    const w = 200
    const spacing = Math.min(260, leaves.length > 1 ? (COLUMN.w - w) / (leaves.length - 1) : 260)
    const span = (leaves.length - 1) * spacing
    const x0 = COLUMN.x + COLUMN.w / 2 - span / 2
    leaves.forEach((n, i) => (n.cx = x0 + i * spacing))
    const place = (n) => {
      n.kids.forEach(place)
      if (n.kids.length) n.cx = (n.kids[0].cx + n.kids[n.kids.length - 1].cx) / 2
    }
    roots.forEach(place)
    const depth = Math.max(0, ...[...by.values()].map((n) => n.depth ?? 0))
    const prims = []
    for (const n of by.values()) {
      if (n.depth === undefined) continue
      const ny = y + n.depth * 140
      prims.push(box(`${name}.${n.id}`, `${name}.${n.id}`, n.cx - w / 2, ny, w, 72, n.label, 'pill mono center'))
      const p = n.parent && by.get(n.parent)
      if (p && p.depth !== undefined) prims.push(line(`${name}.l.${n.id}`, `${name}.${n.id}`, p.cx, y + p.depth * 140 + 72, n.cx, ny))
    }
    return { prims, height: depth * 140 + 72, leaves: leaves.length }
  },

  Browser(name, { title = '', items = [] }, y) {
    const h = 172 + Math.max(0, items.length - 1) * 74
    const prims = [
      box(name, name, COLUMN.x, y, COLUMN.w, h, '', 'win'),
      box(`${name}.dots`, name, COLUMN.x + 22, y + 18, 90, 16, '<i></i><i></i><i></i>', 'dots'),
      box(`${name}.url`, name, COLUMN.x + 130, y + 8, COLUMN.w - 150, 40, title, 'text mono small muted'),
    ]
    items.forEach(([id, t], i) =>
      prims.push(box(`${name}.${id}`, `${name}.${id}`, COLUMN.x + 40, y + 85 + i * 74, 700, 62, item(t), 'item')),
    )
    return { prims, height: h }
  },

  List(name, { items = [] }, y) {
    const prims = items.map(([id, t], i) => box(`${name}.${id}`, `${name}.${id}`, COLUMN.x + 40, y + i * 76, 700, 62, item(t), 'item'))
    return { prims, height: items.length * 76 - 14 }
  },

  Console(name, { lines = [] }, y) {
    const prims = lines.map((l, i) => box(`${name}.${i}`, `${name}.${i}`, COLUMN.x, y + i * 70, COLUMN.w, 60, esc(l), 'text mono out'))
    return { prims, height: lines.length * 70 - 10 }
  },

  Note(name, { text: t = '' }, y) {
    return { prims: [box(name, name, COLUMN.x, y, COLUMN.w, 90, esc(t), 'text eq')], height: 90 }
  },
}

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
// An item's text after " | " is drawn quiet (a tag beside the name).
const item = (s) => { const [a, ...b] = String(s).split(' | '); return esc(a) + (b.length ? `<span class="q">&nbsp;&nbsp;${esc(b.join(' | '))}</span>` : '') }

// How many characters fit on one line of a primitive, from its class: font size and advance (JetBrains
// Mono is 0.6 em wide, Inter about 0.56 em on average) against the box's width minus its padding.
// An estimate the validator can run without a browser; the stage measures the real thing before rendering.
export function capacity(p) {
  const has = (w) => new RegExp(`(^| )${w}( |$)`).test(p.c)
  const mono = has('mono') || has('cod')
  const size = has('big') ? 60 : has('eq') ? 44 : has('small') ? 24 : has('cod') ? 32 : has('mono') ? 31 : 32
  const pad = has('cod') ? 18 : has('center') || has('text') || has('out') ? 12 : 40
  return Math.floor((p.w - pad) / (size * (mono ? 0.6 : 0.56)))
}

/** A set may add pieces: they are merged here by the registry (domains/index.js). */
export function registerPiece(kind, fn) {
  PIECES[kind] = fn
}

const KEYWORDS = /(\/\/.*$)|("[^"]*"|'[^']*'|`[^`]*`)|\b(const|let|function|return|if|else|for|of|in|new|true|false|null|undefined)\b/g
const paint = (s) =>
  esc(s).replace(KEYWORDS, (m, c, q, k) => (c ? `<span class="c">${c}</span>` : q ? `<span class="s">${q}</span>` : `<span class="k">${k}</span>`))

/** The side piece (code) of a screen, as primitives; `hl` are the lit line numbers. */
export function codePrims(lines, screen, hl) {
  const lit = new Set(hl)
  return lines.map((l, i) => ({
    k: `code${screen}.${i}`,
    e: `code.${i}`,
    x: SIDE.x,
    y: SIDE.top + i * SIDE.pitch,
    w: SIDE.w,
    h: SIDE.lineH,
    html: paint(l),
    t: l,
    c: 'cod' + (lit.has(i) ? ' hi' : ''),
  }))
}

/**
 * The model's beats as primitive lists.
 * video = { screens: [{ title, code: string[]|null, beats: [{ say, show: [{ name, kind, props }], hl, mark }] }] }
 * -> [{ say, title, screen, prims: [...], fit: { bottom, columns } }]
 */
export function layoutVideo(video, pieces = PIECES) {
  const out = []
  video.screens.forEach((screen, si) => {
    for (const beat of screen.beats) {
      const prims = screen.code ? codePrims(screen.code, si, beat.hl ?? []) : []
      let y = COLUMN.top
      const problems = []
      beat.show.forEach((piece, n) => {
        const make = pieces[piece.kind]
        if (!make) {
          problems.push(`unknown piece ${piece.kind}`)
          return
        }
        const r = make(piece.name, piece.props ?? {}, y)
        for (const p of r.prims) prims.push(p)
        y += r.height + COLUMN.gap
        if (r.width && r.width > COLUMN.w) problems.push(`${piece.name}: ${piece.kind} is ${r.width}px wide; the column has ${COLUMN.w}`)
        if (piece.kind === 'Tree' && r.leaves > 4) problems.push(`${piece.name}: Tree has ${r.leaves} leaves; at most 4`)
      })
      for (const p of prims) {
        if (p.l || p.html || !p.t) continue
        const max = capacity(p)
        const plain = String(p.t).replace(/<[^>]+>/g, '').replace(/&[a-z]+;/g, ' ')
        if (plain.length > max) problems.push(`"${plain.slice(0, 24)}" is ${plain.length} characters and its box holds ${max}: shorten it (${p.k})`)
      }
      const bottom = y - COLUMN.gap
      if (bottom > COLUMN.bottom) problems.push(`the pieces need ${bottom - COLUMN.top}px of the ${COLUMN.bottom - COLUMN.top}px available`)
      for (const [e, state] of Object.entries(beat.mark ?? {})) {
        let hit = false
        for (const p of prims) if (p.e && (p.e === e || (!e.includes('.') && p.e.endsWith('.' + e)))) { p.c += ' ' + state; hit = true }
        if (!hit) problems.push(`mark ${JSON.stringify(e)} matches no element in this beat`)
      }
      // Without code on the left the pieces would hug the right half of an empty frame: centre them.
      if (!screen.code) {
        const dx = (FRAME.w - COLUMN.w) / 2 - COLUMN.x
        for (const p of prims) {
          if (p.l) { p.l[0] += dx; p.l[2] += dx } else p.x += dx
        }
      }
      out.push({ say: beat.say, title: screen.title, screen: si, prims, problems, bottom })
    }
  })
  return out
}

/** Which light sound belongs to each beat, from what changed (the reference's rule). */
export function soundEvents(beats) {
  return beats.map((b, i) => {
    if (!i) return null
    const a = beats[i - 1]
    if (b.screen !== a.screen) return 'swap'
    const prev = new Map(a.prims.filter((p) => !p.l).map((p) => [p.k, p]))
    const fresh = b.prims.filter((p) => !p.l && (!prev.has(p.k) || prev.get(p.k).c !== p.c || prev.get(p.k).t !== p.t))
    const closes = i === beats.length - 1 || beats[i + 1].screen !== b.screen
    if (fresh.some((p) => /\bok\b/.test(p.c)) || (closes && fresh.some((p) => /\b(solid|hi)\b/.test(p.c)))) return 'ok'
    return fresh.length ? 'tick' : null
  })
}
