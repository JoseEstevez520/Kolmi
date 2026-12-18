import { z } from 'zod'
import { placeImage } from '../../../../pieces/image.js'

// History: small single-purpose pieces that combine with the base and engine pieces on one screen
// (an Image, a Timeline, a List...). The agent composes; the engine gives the picture the room.
//   Figure  one person as a compact card: a portrait (an image id you were given), name, role, dates
//   Quote   a source in the words of its time, and who said it
// Not here yet: a Map with regions lit by period. That needs geographic data (a dependency) or
// per-image coordinates a model cannot give reliably; until then a map is an Image.
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;')
const L = { name: 24, role: 34, dates: 24, quote: 150, by: 36 }
const PORTRAIT = { w: 250, h: 330 }

const Figure = {
  description: `One person as a compact card: Figure(image id, name, role, dates). Ids "name" (the card) and "name.portrait". Name at most ${L.name}, role ${L.role}, dates ${L.dates}.`,
  props: () => z.object({ image: z.string(), name: z.string(), role: z.string(), dates: z.string() }),
  layout(name, { image = '', name: who = '', role = '', dates = '' }, y, B = { x: 1085, w: 780 }) {
    const photo = placeImage(`${name}.portrait`, image, '', B.x, y, Math.min(PORTRAIT.w, B.w * 0.42), PORTRAIT.h + 88)
    const x = B.x + Math.min(PORTRAIT.w, B.w * 0.42) + 36
    const w = B.x + B.w - x
    const units = [
      { k: `${name}.name`, h: 66, t: esc(who), c: 'text big nofill' },
      { k: `${name}.role`, h: 48, t: esc(role), c: 'text muted nofill' },
      { k: `${name}.dates`, h: 70, gap: 14, t: esc(dates), c: 'box eq center' },
    ]
    const total = units.reduce((a, u, i) => a + u.h + (i ? u.gap ?? 4 : 0), 0)
    let top = y + Math.max(0, (photo.h - total) / 2)
    const prims = [...photo.prims]
    units.forEach((u, i) => {
      if (i) top += u.gap ?? 4
      prims.push({ k: u.k, e: u.k === `${name}.dates` ? u.k : name, x, y: top, w, h: u.h, t: u.t, c: u.c })
      top += u.h
    })
    return { prims, height: Math.max(photo.height, top - y) }
  },
  check(props, where, add, ctx) {
    const { image = '' } = props
    if (!image) add(where, 'Figure: it needs an image id (one you were given)')
    else if (ctx?.images && !ctx.images.includes(image)) add(where, `Figure: "${image}" is not one of the images you were given (${ctx.images.join(', ')})`)
    for (const [key, max, what] of [['name', L.name, 'the name'], ['role', L.role, 'the role'], ['dates', L.dates, 'the dates']]) {
      if (String(props[key] ?? '').length > max) add(where, `Figure: ${what} is ${String(props[key]).length} characters; at most ${max}`)
    }
  },
}

const Quote = {
  description: `A text of the time: Quote(text, by). Id "name". Text at most ${L.quote}, by ${L.by}.`,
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

export default {
  name: 'history',
  summary: 'people and sources of the past',
  // The engine pieces a history video uses besides its own: the prompt carries only these.
  pieces: ['Timeline', 'Compare', 'Image'],
  parts: { Figure, Quote },
  example: `root = Video("Augusto", [s1, s2])
s1 = Screen("El emperador", [a1, a2])
s2 = Screen("Sus palabras", [b1])
fig = Figure("file:1", "Augusto", "Primer emperador", "63 a. C. – 14 d. C.")
note = Note("Unió todo el poder")
a1 = Beat("Augusto fue el primer emperador de Roma.", [fig])
a2 = Beat("Reunió todo el poder en sus manos.", [fig, note], [], {"note": "hi"})
quote = Quote("Encontré una Roma de ladrillo y la dejo de mármol.", "Augusto")
b1 = Beat("Él mismo lo resumió así.", [quote])`,
}
