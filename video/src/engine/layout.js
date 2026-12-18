// The stage's layout, as pure functions: a parsed video in, for every beat the list of primitives
// (a box, a line, a text) with a stable key, a box and a style class. No DOM and no coordinates from
// the model: the engine places everything. The browser draws and animates these lists
// (stage.js) and the validator runs the same functions to know, before any voice is paid for,
// whether a beat fits the frame (validate.js).
//
// Frame 1920x1080. Coordinates are in the stage layer, which sits 40 px below the frame's top.
// Left: the title (top) and the side piece (code). Right: the beat's pieces, stacked from the top.
// Bottom: the subtitle. Same grid as the reference this was modelled on.

import { codey } from './codey.js'
import { getAsset } from './assets.js'
import { iconSvg } from './icons.js'

export const FRAME = { w: 1920, h: 1080, layerTop: 40 }
export const COLUMN = { x: 1085, w: 780, top: 150, bottom: 940, gap: 22 }
// Without code, pieces are scaled to fill the room, and they must stay clear of a subtitle that wraps to two
// lines (it starts at y 932, which is 892 in the layer). Beside code the reference's geometry is kept.
export const FREE_BOTTOM = 885
export const SIDE = { x: 60, w: 1000, top: 200, pitch: 66, lineH: 58, maxColumns: 50 }

const MONO = 19 // px per character of the 31 px monospace
const box = (k, e, x, y, w, h, t = '', c = 'box') => ({ k, e, x, y, w, h, t, c })
const text = (k, e, x, y, t, c = '', w = COLUMN.w) => ({ k, e, x, y, w, h: 56, t, c: 'text ' + c })
// Where a piece may draw: a region of the frame. Pieces take it as their last argument; the default is
// the right-hand column that sits beside a code listing.
const COL = { x: COLUMN.x, w: COLUMN.w }
// Lines are not elements a mark can light: only the boxes they join are.
const line = (k, e, x1, y1, x2, y2, c = '') => ({ k, e: null, l: [x1, y1, x2, y2], c })
const rowWidth = (n, w, gap) => n * w + (n - 1) * gap

/** The pieces: each takes (name, props, top, box) and returns { prims, height }. */
export const PIECES = {
  Cells(name, { items = [], label = '', index = true }, y, B = COL) {
    const w = Math.max(90, MONO * Math.max(1, ...items.map((s) => String(s).length)) + 36)
    const prims = []
    let top = y
    if (label) {
      prims.push(text(`${name}.label`, `${name}.label`, B.x, top, label, 'muted small', B.w))
      top += 44
    }
    // A wide region centres its row; the column beside code keeps it left-aligned.
    const x0 = B.w > COLUMN.w ? B.x + (B.w - rowWidth(items.length, w, 8)) / 2 : B.x
    // A cell's identity is its value (the second "5" is `5~2`), so a reordered array moves its cells,
    // an inserted value enters and a removed one leaves. Its element id stays its position: marks light a place.
    const seen = new Map()
    items.forEach((v, i) => {
      const x = x0 + i * (w + 8)
      const n = (seen.get(String(v)) ?? 0) + 1
      seen.set(String(v), n)
      prims.push(box(`${name}#${v}${n > 1 ? '~' + n : ''}`, `${name}.${i}`, x, top, w, 90, String(v), 'box mono center'))
      if (index) prims.push(box(`${name}.${i}i`, `${name}.${i}`, x, top + 94, w, 40, String(i), 'text muted center small'))
    })
    return { prims, height: top - y + 90 + (index ? 44 : 0), width: rowWidth(items.length, w, 8) }
  },

  Vars(name, { entries = [] }, y, B = COL) {
    const prims = entries.flatMap(([n, v], i) => [
      box(`${name}.${n}n`, `${name}.${n}`, B.x, y + i * 92, 240, 68, n, 'text mono right muted'),
      box(`${name}.${n}`, `${name}.${n}`, B.x + 256, y + i * 92, B.w - 256, 68, v, 'box mono'),
    ])
    return { prims, height: entries.length * 92 - 24 }
  },

  Table(name, { title = '', rows = [] }, y, B = COL, ctx = {}) {
    // A title that only repeats the screen's own is left out.
    const same = String(title).trim().toLowerCase() === String(ctx.screenTitle ?? '').trim().toLowerCase()
    const prims = same ? [] : [text(`${name}.title`, `${name}.title`, B.x, y, title, 'muted', B.w)]
    const top = same ? 0 : 66
    // The key column grows with its longest key (a column of short keys keeps the reference's 250 px).
    const kw = Math.min(310, Math.max(250, MONO * Math.max(1, ...rows.map((r) => String(r[0]).length)) + 40))
    rows.forEach(([a, b], i) => {
      prims.push(box(`${name}.${a}k`, `${name}.${a}`, B.x, y + top + i * 76, kw, 66, a, `box${codey(a)}`))
      prims.push(box(`${name}.${a}`, `${name}.${a}`, B.x + kw + 8, y + top + i * 76, B.w - kw - 8, 66, b, `box${codey(b)}`))
    })
    return { prims, height: top + rows.length * 76 - 10 }
  },

  Tree(name, { nodes = [] }, y, B = COL) {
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
    const spacing = Math.min(B.w > COLUMN.w ? 340 : 260, leaves.length > 1 ? (B.w - w) / (leaves.length - 1) : 260)
    const span = (leaves.length - 1) * spacing
    const x0 = B.x + B.w / 2 - span / 2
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

  Browser(name, { title = '', items = [] }, y, B = COL) {
    const h = 172 + Math.max(0, items.length - 1) * 74
    const prims = [
      box(name, name, B.x, y, B.w, h, '', 'win'),
      box(`${name}.dots`, name, B.x + 22, y + 18, 90, 16, '<i></i><i></i><i></i>', 'dots'),
      box(`${name}.url`, name, B.x + 130, y + 8, B.w - 150, 40, title, 'text mono small muted'),
    ]
    items.forEach(([id, t], i) =>
      prims.push(box(`${name}.${id}`, `${name}.${id}`, B.x + 40, y + 85 + i * 74, B.w - 80, 62, item(t), 'item')),
    )
    return { prims, height: h }
  },

  List(name, { items = [] }, y, B = COL) {
    const prims = items.map(([id, t, icon], i) => box(`${name}.${id}`, `${name}.${id}`, B.x + 40, y + i * 76, B.w - 80, 62, iconSvg(icon) + item(t), icon && iconSvg(icon) ? 'item ico-in' : 'item'))
    return { prims, height: items.length * 76 - 14 }
  },

  Console(name, { lines = [] }, y, B = COL) {
    const prims = lines.map((l, i) => box(`${name}.${i}`, `${name}.${i}`, B.x, y + i * 70, B.w, 60, esc(l), 'text mono out'))
    return { prims, height: lines.length * 70 - 10 }
  },

  Note(name, { text: t = '' }, y, B = COL) {
    return { prims: [box(name, name, B.x, y, B.w, 90, esc(t), B.w > 1200 ? 'text eq padded center' : 'text eq padded')], height: 90 }
  },
}

const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
// An item's text after " | " is drawn quiet (a tag beside the name).
const item = (s) => { const [a, ...b] = String(s).split(' | '); return esc(a) + (b.length ? `<span class="q">&nbsp;&nbsp;${esc(b.join(' | '))}</span>` : '') }

// How many characters fit on one line of a primitive, from its class: font size and advance (JetBrains
// Mono is 0.6 em wide, Inter about 0.56 em on average) against the box's width minus its padding.
// An estimate the validator can run without a browser; the stage measures the real thing before rendering.
function fontOf(p) {
  const has = (w) => new RegExp(`(^| )${w}( |$)`).test(p.c)
  const mono = has('mono') || has('cod')
  const size = has('big') ? 60 : has('eq') ? 44 : has('small') ? 28 : has('fine') ? 26 : has('cod') ? 32 : has('mono') ? 31 : 32
  const pad = has('ico-in') ? 94 : has('cod') ? 18 : has('padded') ? 60 : has('center') || has('text') || has('out') ? 12 : 40
  // A box tall enough for several lines (fine print, a quotation) holds that many lines of text.
  return { mono, size, pad, lines: Math.max(1, Math.floor(p.h / (size * 1.35))) }
}

export function capacity(p) {
  const { mono, size, pad, lines } = fontOf(p)
  return Math.floor(((p.w - pad) / (size * (mono ? 0.6 : 0.56))) * lines)
}

// Inter's advance by kind of character, in ems (digits and capitals are wider than the lowercase average).
const em = (ch) => (/[A-ZÁÉÍÓÚÑÜ]/.test(ch) ? 0.69 : /[0-9]/.test(ch) ? 0.62 : /[–—=+<>%&@#]/.test(ch) ? 0.66 : /[ .,:;'!|il]/.test(ch) ? 0.3 : /[mwMW]/.test(ch) ? 0.85 : 0.56)

/** Whether a text, as written, fits its box: the width of its characters against the box's width times the lines it can hold. */
export function textFits(p, plain) {
  const { mono, size, pad, lines } = fontOf(p)
  const width = mono ? [...plain].length * size * 0.6 : [...plain].reduce((sum, ch) => sum + em(ch) * size, 0)
  return width <= (p.w - pad) * lines * (lines > 1 ? 0.92 : 1)
}

/** A set may add pieces: they are merged here by the registry (domains/index.js). */
export function registerPiece(kind, fn) {
  PIECES[kind] = fn
}

const KEYWORDS = /(\/\/.*$)|("[^"]*"|'[^']*'|`[^`]*`)|\b(const|let|function|return|if|else|for|of|in|new|true|false|null|undefined)\b/g
const paint = (s) =>
  esc(s).replace(KEYWORDS, (m, c, q, k) => (c ? `<span class="c">${c}</span>` : q ? `<span class="s">${q}</span>` : `<span class="k">${k}</span>`))

/** The side piece (code) of a screen, as primitives; `hl` are the lit line numbers. */
export function codePrims(lines, screen, hl, dy = 0) {
  const lit = new Set(hl)
  return lines.map((l, i) => ({
    k: `code${screen}.${i}`,
    e: `code.${i}`,
    x: SIDE.x,
    y: SIDE.top + dy + i * SIDE.pitch,
    w: SIDE.w,
    h: SIDE.lineH,
    html: paint(l),
    t: l,
    c: 'cod' + (lit.has(i) ? ' hi' : ''),
  }))
}

// Regions of the frame a piece may take. With code on the left, everything goes in the column beside it.
// Without code the engine composes from the pieces a screen shows: one piece gets a wide centred region,
// two or more are split over two columns. The choice is made once per screen, from every piece its beats
// show, so a piece never jumps between layouts when another one appears.
const REGIONS = {
  column: [{ x: COLUMN.x, w: COLUMN.w }],
  // A piece alone on a screen without code gets the room: it is laid out in a box 1/s as wide and then scaled by s
  // (type, boxes and all), so nothing in the model's plan or in a piece's code has to know.
  one: [{ x: 160, w: 1600 }],
  two: [{ x: 90, w: 840 }, { x: 990, w: 840 }],
}

/**
 * Pieces whose point is a picture or a drawing: they take all the room they are given (the height of the
 * frame), so a screen that has one is composed around it. A set registers its own with `registerFills`.
 */
export const FILLS = new Set(['Image'])
export const registerFills = (...kinds) => kinds.forEach((k) => FILLS.add(k))

/**
 * Which region each of a screen's pieces (by name, in order of first appearance) takes. A picture is the
 * dominant piece wherever it is: alone it takes nearly the whole frame; with others it keeps the larger
 * share from the first beat, beside a narrow column, or, when it is a strip (a panorama), across the top
 * with the others in a row under it, so neither a half frame stays empty nor a thin strip floats in white.
 * `aspects` maps a piece name to its picture's width/height.
 */
export function compose(hasCode, names, kinds, aspects = new Map()) {
  if (hasCode) return { regions: REGIONS.column, of: new Map(names.map((n) => [n, 0])) }
  const big = names.filter((n) => FILLS.has(kinds?.get(n)))
  if (names.length <= 1) return { regions: big.length ? [{ x: 100, w: 1720, top: 100, h: FREE_BOTTOM - 100 }] : REGIONS.one, of: new Map(names.map((n) => [n, 0])) }
  if (big.length === 1) {
    const aspect = aspects.get(big[0]) ?? 1.5
    const of = new Map(names.map((n) => [n, n === big[0] ? 0 : 1]))
    if (aspect >= 2.2) {
      // A strip: across the top (as wide as a good height allows), the others in a row below it.
      const h0 = Math.min(Math.round(1200 / aspect) + 150, 470)
      return { regions: [{ x: 360, w: 1200, top: COLUMN.top, h: h0 }, { x: 100, w: 1720, top: COLUMN.top + h0 + 24, h: FREE_BOTTOM - COLUMN.top - h0 - 24 }], of }
    }
    // The picture is as wide as the room's height lets it be (height minus the caption and credit under it,
    // times its aspect), at most 1040 wide; the column beside it gets everything else, so what stands next
    // to a photo is large instead of a narrow strip.
    const pw = Math.round(Math.max(720, Math.min(1040, (FREE_BOTTOM - 100 - 120) * aspect))) // at least wide enough for the caption under a tall picture
    return { regions: [{ x: 100, w: pw }, { x: 100 + pw + 60, w: 1820 - (100 + pw + 60) }], of }
  }
  // A single line of text (a Note) with another piece goes in a band under it: the piece keeps the width it had when it
  // was alone (so it does not turn from a column into a row when the note arrives) and only gives up a little height.
  const notes = names.filter((n) => kinds?.get(n) === 'Note')
  if (names.length === 2 && notes.length === 1) {
    const band = 170
    const room = FREE_BOTTOM - COLUMN.top
    return {
      regions: [{ x: 160, w: 1600, top: COLUMN.top, h: room - band }, { x: 160, w: 1600, top: FREE_BOTTOM - band + 10, h: band - 10 }],
      of: new Map(names.map((n) => [n, n === notes[0] ? 1 : 0])),
    }
  }
  const half = Math.ceil(names.length / 2)
  return { regions: REGIONS.two, of: new Map(names.map((n, i) => [n, names.length === 2 ? i : i < half ? 0 : 1])) }
}

/**
 * The model's beats as primitive lists.
 * video = { screens: [{ title, code: string[]|null, beats: [{ say, show: [{ name, kind, props }], hl, mark }] }] }
 * -> [{ say, title, screen, prims: [...], problems, bottom }]
 */
/**
 * Pieces that stand for the same thing across beats. A piece keeps its identity by name; a piece that
 * replaces one of the same kind in the next beat (a new `Cells` where the last beat had another,
 * with the values reordered) is taken to be the same piece changing, so its elements are compared by
 * identity: cells move or swap, inserted ones enter, removed ones leave, numbers count up. The model
 * asks for none of this. Returns each beat's show list with an `id` (the identity) beside `name`.
 */
export function resolveIdentity(video) {
  let prev = []
  const ids = new Map() // statement name -> identity, as long as the piece is shown without a gap
  for (const screen of video.screens) {
    for (const beat of screen.beats) {
      const free = prev.filter((p) => !beat.show.some((q) => q.name === p.name))
      const next = new Map()
      beat.show = beat.show.map((piece) => {
        let id = ids.get(piece.name)
        if (id === undefined || !prev.some((p) => p.name === piece.name)) {
          // A different image is a different picture, never the same one changing (its <img> would be swapped under the zoom).
          const twin = free.find((p) => p.kind === piece.kind && (piece.kind !== 'Image' || p.props?.id === piece.props?.id) && !next.has(p.name) && ![...next.values()].includes(ids.get(p.name)))
          id = twin ? ids.get(twin.name) : piece.name
        }
        next.set(piece.name, id)
        return { ...piece, id }
      })
      for (const [name, id] of next) ids.set(name, id)
      prev = beat.show
    }
  }
  return video
}

// The room a piece is given, in its own (unscaled) units; `h` is what an image fills.
// `stack` asks a piece that can lay itself out across or down to go down (a lone chain whose texts leave no room to scale across).
let STACK = false
let CODE_DY = null
const DYS = []
const virtual = (region) => ({ x: region.x / (region.s ?? 1), w: region.w / (region.s ?? 1), h: (region.h ?? FREE_BOTTOM - COLUMN.top) / (region.s ?? 1), stack: STACK })

/**
 * A screen with an image is composed run by run: the beats that show the image get the image and its
 * column, the beats that do not (the model let the picture go) get the whole room for what remains,
 * instead of a small piece lost beside a hole where the picture was. Pieces keep their identity, so the
 * stage moves them from one composition to the other.
 */
function layoutScreen(screen, si, pieces, scale, out) {
  const hasImage = (b) => b.show.some((p) => FILLS.has(p.kind))
  if (screen.code || !screen.beats.some(hasImage)) return layoutRun(screen, si, pieces, scale, out)
  // Composed beat by beat: the picture is the dominant piece from the first beat (alone it takes the frame),
  // and what joins it later takes its place beside or under it, instead of a half frame waiting empty.
  for (const beat of screen.beats) layoutRun({ ...screen, beats: [beat] }, si, pieces, scale, out)
}

function layoutRun(screen, si, pieces, scale, out) {
  {
    const kinds = new Map()
    for (const b of screen.beats) for (const p of b.show) if (!kinds.has(p.id)) kinds.set(p.id, p.kind)
    const names = [...kinds.keys()]
    const aspects = new Map()
    for (const b of screen.beats) for (const p of b.show) {
      const asset = p.kind === 'Image' ? getAsset(p.props?.id) : null
      if (asset && asset.width > 0 && asset.height > 0 && !aspects.has(p.id)) aspects.set(p.id, asset.width / asset.height)
    }
    const composed = compose(Boolean(screen.code), names, kinds, aspects)
    const { of } = composed
    // Without code, the pieces are scaled to fill the room (see layoutVideo); beside code they keep the reference's size.
    // A picture's region stays at 1 (it fits itself to the room); the others take the scale, so what stands
    // beside a picture is as legible as it would be alone.
    const holdsPicture = (r) => names.some((n) => of.get(n) === r && FILLS.has(kinds.get(n)))
    const regions = screen.code ? composed.regions : composed.regions.map((r, i) => ({ ...r, s: holdsPicture(i) ? 1 : scale }))
    // First pass: how tall is the tallest stack in each region over the screen's beats?
    const tallest = regions.map(() => 0)
    {
      for (const beat of screen.beats) {
        const used = regions.map(() => 0)
        for (const piece of beat.show) {
          const make = pieces[piece.kind]
          if (!make) continue
          const r = of.get(piece.id)
          const sc = regions[r].s ?? 1
          used[r] += make(piece.id, piece.props ?? {}, 0, virtual(regions[r]), { screenTitle: screen.title }).height * sc + COLUMN.gap
        }
        used.forEach((h, r) => (tallest[r] = Math.max(tallest[r], h - COLUMN.gap)))
      }
    }
    const room = (screen.code ? COLUMN.bottom : FREE_BOTTOM) - COLUMN.top
    const rooms = regions.map((r) => r.h ?? room)
    // Beside code, the code and what stands beside it are one block, centred in the free height (not stuck to the top).
    const codeHeight = screen.code ? SIDE.top - COLUMN.top + (screen.code.length - 1) * SIDE.pitch + SIDE.lineH : 0
    const own = screen.code ? Math.max(0, Math.min(150, Math.floor((FREE_BOTTOM - COLUMN.top - Math.max(codeHeight, ...tallest)) / 2))) : 0
    if (screen.code) DYS.push(own)
    // One shift for the whole video (the tightest screen's), so a piece that stays across code screens does not move.
    const dy = screen.code ? (CODE_DY ?? own) : 0
    const offset = tallest.map((h, r) => (screen.code ? dy : Math.max(0, Math.floor((rooms[r] - h) / 2))))
    for (const beat of screen.beats) {
      const prims = screen.code ? codePrims(screen.code, si, beat.hl ?? [], dy) : []
      const ys = regions.map((reg, r) => (reg.top ?? COLUMN.top) + offset[r])
      const problems = []
      beat.show.forEach((piece) => {
        const make = pieces[piece.kind]
        if (!make) {
          problems.push(`unknown piece ${piece.kind}`)
          return
        }
        const r = of.get(piece.id)
        const sc = regions[r].s ?? 1
        const res = make(piece.id, piece.props ?? {}, ys[r] / sc, virtual(regions[r]), { marks: beat.mark ?? {}, screenTitle: screen.title })
        // Keys follow the piece's identity; element ids (what a mark names) follow the name the plan gave it.
        for (const p of res.prims) {
          if (p.e && p.e.startsWith(piece.id + '.')) p.e = piece.name + p.e.slice(piece.id.length)
          if (sc !== 1) {
            // Positions are final; the box keeps its own size and the stage scales it from its corner.
            p.x = p.x === undefined ? p.x : p.x * sc
            p.y = p.y === undefined ? p.y : p.y * sc
            if (p.l) p.l = p.l.map((v) => v * sc)
            p.s = sc
          }
          prims.push(p)
        }
        ys[r] += res.height * sc + COLUMN.gap
        if (res.width && res.width > virtual(regions[r]).w) problems.push(`${piece.name}: ${piece.kind} is ${res.width}px wide; its space has ${regions[r].w}`)
        if (piece.kind === 'Tree' && res.leaves > 4) problems.push(`${piece.name}: Tree has ${res.leaves} leaves; at most 4`)
      })
      for (const p of prims) {
        if (p.l || p.html || !p.t) continue
        const max = capacity(p)
        const plain = String(p.t).replace(/<[^>]+>/g, '').replace(/&[a-z]+;/g, ' ')
        if (plain.length > max || !textFits(p, plain)) problems.push(`"${plain.slice(0, 24)}" is ${plain.length} characters and its box holds ${max}: shorten it (${p.k})`)
      }
      problems.push(...overlaps(prims))
      const bottom = Math.max(...ys) - COLUMN.gap
      regions.forEach((_, r) => {
        const used = ys[r] - COLUMN.gap - ((regions[r].top ?? COLUMN.top) + offset[r])
        if (used > rooms[r]) problems.push(`the pieces need ${Math.round(used)}px of the ${Math.round(rooms[r])}px available`)
      })
      for (const [e, state] of Object.entries(beat.mark ?? {})) {
        let hit = false
        for (const p of prims) if (p.e && (p.e === e || (!e.includes('.') && p.e.endsWith('.' + e)))) { p.c += ' ' + state; hit = true }
        if (!hit) problems.push(`mark ${JSON.stringify(e)} matches no element in this beat`)
      }
      focus(prims)
      out.push({ say: beat.say, title: screen.title, screen: si, prims, problems, bottom })
    }
  }
}

/**
 * Two things that carry text (or an image) whose boxes cross by more than a few pixels without one
 * holding the other: the same rule the page applies to what it draws (stage.js), run here so the model
 * is told before a render. Lines and arrowheads are meant to cross and carry no text.
 */
export function overlaps(prims) {
  const boxes = prims
    .filter((p) => !p.l && p.w && p.h && ((p.t && String(p.t).trim()) || /\bimage\b/.test(p.c)) && !/\b(hide|off)\b/.test(p.c))
    .map((p) => ({ p, ...inked(p) }))
  const out = []
  for (let i = 0; i < boxes.length; i++) {
    for (let j = i + 1; j < boxes.length; j++) {
      const a = boxes[i], b = boxes[j]
      const w = Math.min(a.r, b.r) - Math.max(a.x, b.x), h = Math.min(a.b, b.b) - Math.max(a.y, b.y)
      if (w <= 6 || h <= 6) continue
      const holds = (o, n) => o.x <= n.x + 2 && o.r >= n.r - 2 && o.y <= n.y + 2 && o.b >= n.b - 2
      if (holds(a, b) || holds(b, a)) continue
      const name = (q) => String(q.p.t || 'image').replace(/<[^>]+>/g, '').slice(0, 20)
      out.push(`"${name(a)}" overlaps "${name(b)}": give them more room (fewer or shorter labels)`)
    }
  }
  return out
}

/** The area a primitive visibly occupies: its whole box when it has a fill or is an image, only the text's own band when it is bare text. */
function inked(p) {
  const s = p.s ?? 1
  const box = { x: p.x, y: p.y, r: p.x + p.w * s, b: p.y + p.h * s }
  const has = (w) => new RegExp(`(^| )${w}( |$)`).test(p.c)
  if (!has('text') || has('box') || has('pill') || has('item') || has('win') || has('image') || has('card')) return box
  const size = (has('big') ? 60 : has('eq') ? 44 : has('small') ? 28 : has('fine') ? 26 : has('mono') ? 31 : 32) * s
  const plain = String(p.t).replace(/<[^>]+>/g, '')
  const width = Math.min(p.w * s, plain.length * size * (has('mono') ? 0.6 : 0.56) + 12 * s)
  const lines = Math.max(1, Math.ceil((plain.length * size * 0.56) / Math.max(1, p.w * s - 12 * s)))
  const height = Math.min(p.h * s, lines * size * 1.3)
  const x = has('center') ? box.x + (p.w * s - width) / 2 : has('right') ? box.r - width : box.x
  const y = box.y + (p.h * s - height) / 2
  return { x, y, r: x + width, b: y + height }
}

// What a scale can break: text that no longer fits its box, a piece that grows wider or taller than its space.
const SCALE_PROBLEM = /characters and its box holds|px wide|need [\d.]+px|overlaps/

/**
 * The model's beats as primitive lists, screen by screen. A screen without code is scaled to fill the
 * frame: the largest scale (up to 2x for a lone piece, 1.6x for two) at which every beat still fits, so
 * a short list is large and a dense table is as large as it can be; the plan never says.
 */
export function layoutVideo(video, pieces = PIECES) {
  resolveIdentity(video)
  const out = []
  // First look at every code screen to find how much room the tightest one leaves, then lay them out with that shift.
  DYS.length = 0
  CODE_DY = null
  video.screens.forEach((screen, si) => { if (screen.code) layoutScreen(screen, si, pieces, 1, []) })
  CODE_DY = DYS.length ? Math.min(...DYS) : null
  video.screens.forEach((screen, si) => {
    if (screen.code) return layoutScreen(screen, si, pieces, 1, out)
    // Each beat is composed and scaled on its own: what a beat shows fills the frame, so a piece that is alone for a
    // beat is large and does not leave half the frame empty for what only joins it later. A piece that stays across beats
    // keeps its identity, so the stage moves and rescales it between them.
    for (const beat of screen.beats) {
      const one = { ...screen, beats: [beat] }
      const names = new Set(beat.show.map((p) => p.id))
      // An image fills the room by itself; scaling its region would only make its caption and credit eat the height.
      const hasImage = beat.show.some((p) => FILLS.has(p.kind))
      const top = hasImage ? (names.size <= 1 ? 1 : 1.8) : names.size <= 1 ? 2.6 : 1.8
      const search = (stack) => {
        STACK = stack
        try {
          for (let s = top; s >= 1; s = Math.round((s - 0.1) * 10) / 10) {
            const tried = []
            layoutScreen(one, si, pieces, s, tried)
            if (s === 1 || !tried.some((b) => b.problems.some((m) => SCALE_PROBLEM.test(m)))) return { s, tried }
          }
        } finally {
          STACK = false
        }
      }
      let best = search(false)
      // A piece that can run down instead of across may reach a larger scale that way (long texts across leave no room to grow).
      if (best.s < top - 0.05) {
        const down = search(true)
        if (down.s >= best.s + 0.3) best = down
      }
      out.push(...best.tried)
    }
  })
  return out
}


const LIT = /\b(hi|solid|ok|bad)\b/

/**
 * Focus, for every piece alike: in a piece where the beat lights something, what is not lit is
 * dimmed so the eye goes to it. A piece with nothing lit stays in full view, and so do windows,
 * lines and other pieces. Nothing for the model to write.
 */
export function focus(prims) {
  const piece = (p) => (p.e && p.e.includes('.') ? p.e.split('.')[0] : null)
  const lit = new Set(prims.filter((p) => piece(p) && LIT.test(p.c)).map(piece))
  for (const p of prims) {
    const owner = piece(p)
    if (owner && lit.has(owner) && !LIT.test(p.c) && !/\boff\b|\bhide\b/.test(p.c)) p.c += ' dim'
  }
}

/** Which light sound belongs to each beat, from what changed (the reference's rule). */
export function soundEvents(beats) {
  return beats.map((b, i) => {
    if (!i) return null
    const a = beats[i - 1]
    if (b.screen !== a.screen) return 'swap'
    const prev = new Map(a.prims.filter((p) => !p.l).map((p) => [p.k, p]))
    const plain = (c) => c.replace(' dim', '') // focus is not an event
    const fresh = b.prims.filter((p) => !p.l && (!prev.has(p.k) || plain(prev.get(p.k).c) !== plain(p.c) || prev.get(p.k).t !== p.t))
    const closes = i === beats.length - 1 || beats[i + 1].screen !== b.screen
    if (fresh.some((p) => /\bok\b/.test(p.c)) || (closes && fresh.some((p) => /\b(solid|hi)\b/.test(p.c)))) return 'ok'
    return fresh.length ? 'tick' : null
  })
}
