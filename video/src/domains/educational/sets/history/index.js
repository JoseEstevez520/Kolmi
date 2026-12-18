import { z } from 'zod'
import { registerFills } from '../../../../engine/layout.js'
import { checkIcon, iconSvg } from '../../../../engine/icons.js'
import { placeImage } from '../../../../pieces/image.js'

// History: pieces that are a unit of picture and text, so a video about the past is made of large
// photographs, maps and dates that belong together. Each one brings its own layout; the plan only names
// what to show. Photos are ids the model was given (see Image); marks light one element: "name.<id>".
//   Era        one period: a big photo, its dates as a band, up to four highlights
//   Figure     one person: a portrait, role, dates and facts
//   Chronicle  periods one after another: the photo (or map) changes with the lit period, on a date band
//   Quote      a source in the words of the time, and who said it
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
const L = { name: 24, dates: 24, role: 34, point: 32, id: 12, label: 16, when: 18, quote: 150, by: 36 }
const ROOM = 735

// Photo on one side, a column of text units on the other, centred against the photo.
function profile(name, { image = '' }, y, B, { share, head, points }) {
  const gap = 40
  const room = B.h ?? ROOM
  const photoW = Math.round(B.w * share)
  const colX = B.x + photoW + gap
  const colW = B.w - photoW - gap
  const photo = placeImage(name, image, '', B.x, y, photoW, room)
  const prims = [...photo.prims]
  const units = []
  head(colX, colW).forEach((u) => units.push(u))
  points.forEach(([id, text, icon], i) => units.push({ k: `${name}.${id}`, e: `${name}.${id}`, h: 62, gap: i ? 14 : 34, t: (iconSvg(icon) ? iconSvg(icon) : '') + esc(text), html: true, c: iconSvg(icon) ? 'item ico-in' : 'item' }))
  const total = units.reduce((a, u, i) => a + u.h + (i ? u.gap ?? 16 : 0), 0)
  let top = y + Math.max(0, (photo.h - total) / 2)
  units.forEach((u, i) => {
    if (i) top += u.gap ?? 16
    const prim = { k: u.k, e: u.e, x: u.x ?? colX, y: top, w: u.w ?? colW, h: u.h, c: u.c }
    if (u.html) prim.html = u.t
    else prim.t = u.t
    prims.push(prim)
    top += u.h
  })
  return { prims, height: Math.max(photo.height, top - y) }
}

const checkProfile = (props, where, add, ctx, piece, limits) => {
  const { image = '', points = [] } = props
  if (!image) add(where, `${piece}: it needs an image id (one you were given)`)
  else if (ctx?.images && !ctx.images.includes(image)) add(where, `${piece}: "${image}" is not one of the images you were given (${ctx.images.join(', ')})`)
  for (const [key, max, what] of limits) if (String(props[key] ?? '').length > max) add(where, `${piece}: ${what} is ${String(props[key]).length} characters; at most ${max}`)
  if (points.length > (piece === 'Figure' ? 3 : 4)) add(where, `${piece}: ${points.length} points; at most ${piece === 'Figure' ? 3 : 4}`)
  const seen = new Set()
  points.forEach((p, i) => {
    if (!Array.isArray(p) || p.length < 2) return add(where, `${piece}: point ${i + 1} is [id, text, icon?]`)
    if (seen.has(p[0])) add(where, `${piece}: the id "${p[0]}" is used twice`)
    seen.add(p[0])
    if (String(p[0]).length > L.id) add(where, `${piece}: the id "${p[0]}" is longer than ${L.id}`)
    if (String(p[1]).length > L.point) add(where, `${piece}: a point is ${String(p[1]).length} characters; at most ${L.point}`)
    checkIcon(p[2], where, add, piece)
  })
}

const Era = {
  description: `One period: a large photo or map (an image id you were given), its name, its dates as a band and up to 4 highlights [id, text, icon?]. Ids "name.dates", "name.<id>" and "name" (the photo). Name at most ${L.name}, dates ${L.dates}, a highlight ${L.point} characters.`,
  props: () => z.object({ image: z.string(), name: z.string(), dates: z.string(), points: z.array(z.array(z.string())).optional() }),
  layout(name, props, y, B = { x: 100, w: 1720, h: ROOM }) {
    const { name: era = '', dates = '', points = [] } = props
    return profile(name, props, y, B, {
      share: 0.58,
      points,
      head: () => [
        { k: `${name}.name`, e: `${name}.name`, t: esc(era), h: 70, c: 'text big nofill' },
        { k: `${name}.dates`, e: `${name}.dates`, t: esc(dates), h: 86, gap: 10, c: 'box eq center' },
      ],
    })
  },
  check: (props, where, add, ctx) => checkProfile(props, where, add, ctx, 'Era', [['name', L.name, 'the name'], ['dates', L.dates, 'the dates']]),
}

const Figure = {
  description: `One person: a portrait (an image id you were given), name, role, dates and up to 3 facts [id, text, icon?]. Ids "name.dates", "name.<id>" and "name" (the portrait). Name at most ${L.name}, role ${L.role}, dates ${L.dates}, a fact ${L.point} characters.`,
  props: () => z.object({ image: z.string(), name: z.string(), role: z.string(), dates: z.string(), points: z.array(z.array(z.string())).optional() }),
  layout(name, props, y, B = { x: 100, w: 1720, h: ROOM }) {
    const { name: who = '', role = '', dates = '', points = [] } = props
    return profile(name, props, y, B, {
      share: 0.34,
      points,
      head: () => [
        { k: `${name}.name`, e: `${name}.name`, t: esc(who), h: 70, c: 'text big nofill' },
        { k: `${name}.role`, e: `${name}.name`, t: esc(role), h: 50, gap: 4, c: 'text muted nofill' },
        { k: `${name}.dates`, e: `${name}.dates`, t: esc(dates), h: 76, gap: 14, c: 'box eq center' },
      ],
    })
  },
  check: (props, where, add, ctx) => checkProfile(props, where, add, ctx, 'Figure', [['name', L.name, 'the name'], ['role', L.role, 'the role'], ['dates', L.dates, 'the dates']]),
}

// Periods one after another: the picture shows the lit period and the band under it lists them all.
const Chronicle = {
  description: `Periods in order [id, label, dates, image id]: one large photo or map at a time, the one of the period you light with a mark ("name.<id>"; the first by default), above a band that lists every period. 2 to 5 periods; label at most ${L.label}, dates ${L.when}. The photo changes when the lit period changes.`,
  props: () => z.object({ items: z.array(z.array(z.string())) }),
  layout(name, { items = [] }, y, B = { x: 100, w: 1720, h: ROOM }, ctx = {}) {
    const room = B.h ?? ROOM
    const bandH = 124
    const areaH = room - bandH - 28
    const marks = ctx.marks ?? {}
    const lit = (id) => ['hi', 'solid', 'ok', 'bad'].includes(marks[`${name}.${id}`] ?? marks[id])
    const current = items.find(([id]) => lit(id))?.[0] ?? items[0]?.[0]
    const prims = []
    for (const [id, , , image] of items) {
      if (!image) continue
      const p = placeImage(`${name}.${id}`, image, '', B.x, y, B.w, areaH)
      for (const q of p.prims) prims.push(id === current ? q : { ...q, c: `${q.c} hide` })
    }
    const n = Math.max(1, items.length)
    const gap = 16
    const segW = (B.w - gap * (n - 1)) / n
    const top = y + areaH + 28
    items.forEach(([id, label, dates], i) => {
      const x = B.x + i * (segW + gap)
      prims.push({ k: `${name}.${id}.card`, e: `${name}.${id}`, x, y: top, w: segW, h: bandH, t: '', c: 'item' })
      prims.push({ k: `${name}.${id}.label`, e: `${name}.${id}`, x, y: top + 10, w: segW, h: 56, t: esc(label), c: 'text center nofill' })
      prims.push({ k: `${name}.${id}.dates`, e: `${name}.${id}`, x, y: top + 66, w: segW, h: 44, t: esc(dates ?? ''), c: 'text center small muted nofill' })
    })
    return { prims, height: areaH + 28 + bandH }
  },
  check(props, where, add, ctx) {
    const items = props.items ?? []
    if (items.length < 2 || items.length > 5) add(where, `Chronicle: ${items.length} periods; between 2 and 5`)
    const seen = new Set()
    items.forEach((it, i) => {
      if (!Array.isArray(it) || it.length < 3) return add(where, `Chronicle: period ${i + 1} is [id, label, dates, image id]`)
      const [id, label, dates, image] = it
      if (seen.has(id)) add(where, `Chronicle: the id "${id}" is used twice`)
      seen.add(id)
      if (String(id).length > L.id) add(where, `Chronicle: the id "${id}" is longer than ${L.id}`)
      if (label.length > L.label) add(where, `Chronicle: a label is ${label.length} characters; at most ${L.label}`)
      if (dates.length > L.when) add(where, `Chronicle: dates are ${dates.length} characters; at most ${L.when}`)
      if (image && ctx?.images && !ctx.images.includes(image)) add(where, `Chronicle: "${image}" is not one of the images you were given (${ctx.images.join(', ')})`)
    })
  },
}

// A source in the words of its time: large type, the author under it.
const Quote = {
  description: `A text of the time and who said or wrote it: Quote(text, by). Ids "name" (all of it). Text at most ${L.quote} characters, by ${L.by}.`,
  props: () => z.object({ text: z.string(), by: z.string() }),
  layout(name, { text = '', by = '' }, y, B = { x: 1085, w: 780 }) {
    const w = Math.min(B.w, 1100)
    const x = B.x + (B.w - w) / 2
    const lines = Math.max(1, Math.ceil((text.length * 44 * 0.56) / (w - 120)))
    const h = lines * 60 + 40
    return {
      prims: [
        { k: `${name}.card`, e: name, x, y, w, h: h + 96, t: '', c: 'card' },
        { k: `${name}.mark`, e: name, x: x + 28, y: y + 4, w: 90, h: 90, t: '“', c: 'text big center nofill' },
        { k: `${name}.text`, e: name, x: x + 60, y: y + 60, w: w - 120, h, t: esc(text), c: 'text eq nofill' },
        { k: `${name}.by`, e: name, x: x + 60, y: y + 60 + h + 8, w: w - 120, h: 44, t: `— ${esc(by)}`, c: 'text muted right nofill' },
      ],
      height: h + 96,
    }
  },
  check(props, where, add) {
    if ((props.text ?? '').length > L.quote) add(where, `Quote: the text is ${props.text.length} characters; at most ${L.quote}`)
    if ((props.by ?? '').length > L.by) add(where, `Quote: "by" is ${props.by.length} characters; at most ${L.by}`)
  },
}

registerFills('Era', 'Figure', 'Chronicle')

export default {
  name: 'history',
  summary: 'eras, people and sources, built around large photos and maps',
  parts: { Era, Figure, Chronicle, Quote },
  example: `root = Video("Augusto", [s1, s2, s3, s4])
s1 = Screen("La República", [a1, a2])
s2 = Screen("El primer emperador", [b1, b2])
s3 = Screen("Del mapa a otro mapa", [c1, c2])
s4 = Screen("Sus palabras", [d1])
era = Era("file:1", "La República", "509 – 27 a. C.", [["cons", "Dos cónsules cada año", "users"], ["sen", "El Senado manda", "shield"]])
a1 = Beat("Roma se gobernó siglos sin rey.", [era])
a2 = Beat("Cada año se elegían dos cónsules.", [era], [], {"era.cons": "solid"})
fig = Figure("file:2", "Augusto", "Primer emperador", "63 a. C. – 14 d. C.", [["power", "Concentró el poder", "user"]])
b1 = Beat("Augusto reunió todo el poder en sus manos.", [fig])
b2 = Beat("Y así acabó la República.", [fig], [], {"fig.power": "solid"})
crono = Chronicle([["rep", "República", "509 a. C.", "file:3"], ["imp", "Imperio", "27 a. C.", "file:4"]])
c1 = Beat("Así era el territorio de la República.", [crono])
c2 = Beat("Y así el del Imperio.", [crono], [], {"crono.imp": "solid"})
quote = Quote("Encontré una Roma de ladrillo y la dejo de mármol.", "Augusto")
d1 = Beat("Él mismo resumió su obra con una frase.", [quote])`,
}
