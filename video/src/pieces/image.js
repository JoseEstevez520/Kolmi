import { z } from 'zod'
import { getAsset } from '../engine/assets.js'

// A picture the model names by an id it was given (file:123, commons:Name.jpg, openverse:<uuid>),
// never by URL, position or motion. The engine composes it, fits it to its box keeping its aspect,
// writes a short caption and the author/licence credit under it, and gives it a slow Ken Burns zoom
// while it stays on screen. A mark lights the whole image (`solid` on "name" outlines it); there is
// no zone highlighting, because a zone needs coordinates a model cannot give reliably, so the whole
// image is the unit that can be lit. Without a sourced asset the piece draws a 3:2 grey box.
const LIMITS = { id: 150, caption: 60 }
const ROOM = 735 // the height the column offers when the box does not say (FREE_BOTTOM - COLUMN.top)
const GAP = 16
const CAPTION_H = 46
const CREDIT_H = 72 // two lines of fine print: a long credit wraps instead of being cut
const FALLBACK = { aspect: 3 / 2, credit: 'credit shown here' }

const escAttr = (s) =>
  String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;').replace(/'/g, '&#39;')

/**
 * A picture in a box: the image fitted to the room left under its caption and credit (keeping its aspect),
 * centred in the box's width, with the caption and credit as primitives under it. Other pieces that show a
 * picture (a portrait beside facts, a photo with a date band) call this so they all treat images alike.
 * Returns { prims, height, w, h } where w and h are the image's own size.
 */
export function placeImage(name, id, caption, x, y, boxW, boxH) {
  const asset = getAsset(id)
  const aspect = asset && asset.width > 0 && asset.height > 0 ? asset.width / asset.height : FALLBACK.aspect
  const credit = asset ? asset.credit || '' : FALLBACK.credit // an asset without a credit (the author's own drawing) shows no credit line
  const creditH = !credit ? 0 : credit.length * 26 * 0.56 < boxW - 24 ? 40 : CREDIT_H // one line when it fits, two when it must wrap
  const under = (caption ? CAPTION_H + GAP : 0) + (credit ? creditH + GAP : 0)
  const h = Math.max(60, Math.min(boxH - under, boxW / aspect))
  const w = h * aspect
  const ix = x + (boxW - w) / 2
  const prims = []
  const src = asset?.src ? ` src="${escAttr(asset.src)}"` : ''
  prims.push({ k: name, e: name, x: ix, y, w, h, html: src ? `<img${src} alt="${escAttr(caption || id)}">` : '', t: '', c: 'image zoom' })
  let top = y + h + GAP
  if (caption) {
    prims.push({ k: `${name}.caption`, e: `${name}.caption`, x, y: top, w: boxW, h: CAPTION_H, t: caption, c: 'text small center' })
    top += CAPTION_H + GAP
  }
  if (!credit) return { prims, height: Math.max(h, top - GAP - y), w, h }
  prims.push({ k: `${name}.credit`, e: null, x, y: top, w: boxW, h: creditH, t: credit, c: 'text fine muted center' })
  return { prims, height: top + creditH - y, w, h }
}

export default {
  description: `A picture you name by an id you were given (file:123, commons:Name.jpg, openverse:<uuid>, diagram:5:1), never a URL. Ids "name" (the image) and "name.caption"; mark "name" solid to outline it. Id at most ${LIMITS.id} characters, caption at most ${LIMITS.caption}.`,
  props: () => z.object({ id: z.string(), caption: z.string().optional() }),
  layout(name, { id = '', caption = '' }, y, B = { x: 1085, w: 780, h: ROOM }) {
    return placeImage(name, id, caption, B.x, y, B.w, B.h ?? ROOM)
  },
  check(props, where, add, ctx) {
    const id = props?.id ?? ''
    if (!id) add(where, 'Image: it needs an id (the identifier you were given)')
    else if (id.length > LIMITS.id) add(where, `Image: the id is ${id.length} characters; at most ${LIMITS.id}`)
    if ((props?.caption ?? '').length > LIMITS.caption) add(where, `Image: the caption is ${props.caption.length} characters; at most ${LIMITS.caption}`)
    if (ctx?.images && !ctx.images.includes(id)) {
      add(where, `Image: "${id}" is not one of the images you were given (${ctx.images.join(', ')})`)
    }
  },
  example: `root = Video("The Roman Forum", [s])
s = Screen("The Forum", [b1, b2, b3])
photo = Image("commons:Roman Forum.jpg", "The Forum today")
b1 = Beat("The Roman Forum was the heart of the city.", [photo])
b2 = Beat("Here it stands today, between the Palatine and the Capitol.", [], 0, {"photo": "solid"})
b3 = Beat("Its ruins outline the old public square.", [photo])`,
}
