import gsap from 'gsap'
import { FRAME } from './layout.js'

// The stage: draws the layout's primitives once (one element per stable key) and animates the
// difference between beats on one paused GSAP timeline, which is what HyperFrames seeks. The same
// key between two beats moves and changes (500 ms, ease in-out); a new one fades in rising 18 px;
// one that is gone fades out. State changes (a lit cell, a highlighted line) are colour tweens.

export const TRANSITION = 0.5
export const SETTLE = 0.9 // when a beat has surely finished entering (a new screen waits 0.2 s for the old one to go)
const EASE = 'power3.inOut'
const RISE = 18
const HOP = 26 // a cell that changes place with another lifts or dips this far, so two cells swapping pass each other

const NUMBER = /-?\d+(?:[.,]\d+)?/g

/**
 * The texts a number passes through on its way from one text to the next, when the two differ only in
 * numbers ("5" to "12", "Pulpo · 12" to "Pulpo · 15"); null when they differ otherwise. The steps are
 * set at fixed times on the timeline, so seeking anywhere shows the right figure.
 */
export function countUp(from, to) {
  if (from === to || /[<>]/.test(from + to)) return null
  const a = from.match(NUMBER), b = to.match(NUMBER)
  if (!a || !b || a.length !== b.length || from.replace(NUMBER, '#') !== to.replace(NUMBER, '#')) return null
  const num = (t) => parseFloat(t.replace(',', '.'))
  const jump = Math.max(...a.map((t, i) => Math.abs(num(b[i]) - num(t))))
  if (!(jump > 0)) return null
  const steps = Math.min(14, Math.max(4, Math.round(jump)))
  const out = []
  for (let k = 1; k <= steps; k++) {
    const e = k / steps
    const eased = e < 0.5 ? 4 * e * e * e : 1 - Math.pow(-2 * e + 2, 3) / 2
    let i = 0
    out.push(to.replace(NUMBER, (target) => {
      const start = num(a[i++])
      const decimals = (target.split(/[.,]/)[1] ?? '').length
      if (k === steps) return target
      return (start + (num(target) - start) * eased).toFixed(decimals).replace('.', target.includes(',') ? ',' : '.')
    }))
  }
  return out
}

/**
 * A prim with class `zoom` (an image) zooms once per run of consecutive beats that keep it, not per
 * beat. Returns each run as `{ key, from, to }`, with `from` and `to` inclusive beat indexes.
 */
export function zoomRuns(beats) {
  const runs = []
  const open = new Map()
  beats.forEach((beat, i) => {
    const keys = new Set(beat.prims.filter((p) => /\bzoom\b/.test(p.c)).map((p) => p.k))
    for (const [key, from] of open) {
      if (!keys.has(key)) {
        runs.push({ key, from, to: i - 1 })
        open.delete(key)
      }
    }
    for (const key of keys) if (!open.has(key)) open.set(key, i)
  })
  for (const [key, from] of open) runs.push({ key, from, to: beats.length - 1 })
  return runs
}

function tokens() {
  const css = getComputedStyle(document.documentElement)
  const t = (name) => css.getPropertyValue(`--v-${name}`).trim()
  return Object.fromEntries(
    ['bg', 'ink', 'muted', 'box', 'pill', 'item', 'item-border', 'window', 'line', 'accent', 'accent-ink', 'hi', 'hi-strong', 'bad', 'bad-ink', 'ok', 'ok-ink'].map((n) => [n, t(n)]),
  )
}

/** What a prim looks like for its classes: background, text colour, opacity, text decoration, outline. */
export function look(c, T, area = 0) {
  const has = (w) => new RegExp(`(^| )${w}( |$)`).test(c)
  // Clear, but in the page's own colour: a tween from clear to a tint then passes through light tones, not through grey (rgba(0,0,0,0) is black).
  const clear = /^#[0-9a-f]{6}$/i.test(T.bg) ? `rgba(${[1, 3, 5].map((i) => parseInt(T.bg.slice(i, i + 2), 16)).join(',')},0)` : 'rgba(255,255,255,0)'
  let bg = clear
  if (has('box')) bg = T.box
  if (has('pill')) bg = T.pill
  if (has('item')) bg = T.item
  if (has('win')) bg = T.window
  if (has('image')) bg = T.window // an image's <img> covers the box; what is transparent in it (a PNG, an SVG) shows this light neutral, in every state
  // `part`: a drawn shape (an organelle, a region) that is coloured, not boxed: its svg uses currentColor, so a
  // lit part takes the accent (or the state's colour) and the rest sit in quiet tints. No box fill.
  if (has('part')) {
    let ink = T['item-border']
    if (has('hi')) ink = T.hi
    if (has('solid')) ink = T.accent
    if (has('ok')) ink = T['ok-ink']
    if (has('bad')) ink = T['bad-ink']
    return { bg: clear, fg: ink, op: has('off') ? 0.35 : has('dim') ? 0.62 : has('hide') ? 0 : 1, deco: 'none', shadow: 'none' }
  }
  const base = bg
  let fg = has('muted') ? T.muted : T.ink
  let op = 1
  let deco = 'none'
  // An unlit `item` keeps its hairline border (the class draws it; an inline `none` would erase it after the first change).
  let shadow = has('item') ? `inset 0 0 0 2px ${T['item-border']}` : 'none'
  const image = has('image')
  if (has('hi') && !image) { bg = T.hi; shadow = 'none' }
  // `solid` is the strong light. On a small shape (a pill, a chip) it is the accent with its ink; on a large block (a table row, a card)
  // that colour would shout, so it is a deeper tint with an accent ring and the normal ink.
  const big = area > 12000 || has('nofill') // the parts of a card follow their card, which is always large
  if (has('solid') && !image) {
    shadow = 'none'
    if (big) { bg = T['hi-strong']; if (!has('bare') && !has('nofill')) shadow = `inset 0 0 0 4px ${T.accent}` } else { bg = T.accent; if (!has('bare')) fg = T['accent-ink'] }
  }
  if (has('ok') && !image) { bg = T.ok; fg = T['ok-ink']; shadow = 'none' }
  if (has('bad') && !image) { bg = T.bad; fg = T['bad-ink']; shadow = 'none' }
  if (has('off')) op = 0.35
  if (has('dim')) op = Math.min(op, 0.8) // still readable: focus guides the eye, it does not hide
  if (has('hide')) op = 0
  if (has('strike')) { deco = 'line-through'; fg = T.muted }
  // A piece that draws one element in several parts lights a single `card` behind them (its parts
  // are `nofill`: they change ink only), so a lit element is one shape with the same margin all round.
  if (has('nofill') || has('bare')) bg = base
  if (has('image') && has('solid')) shadow = `0 0 0 5px ${T.accent}` // the <img> covers the fill, so outline instead
  return { bg, fg, op, deco, shadow }
}

export function buildStage(root, beats, starts, total, lead = 0) {
  const T = tokens()
  const titleEl = root.querySelector('#title')
  const layerEl = root.querySelector('#layer')
  const linesEl = root.querySelector('#lines')
  const subEl = root.querySelector('#sub')
  const tl = gsap.timeline({ paused: true })
  const els = new Map()

  const make = (p) => {
    if (els.has(p.k)) return els.get(p.k)
    let el
    if (p.l) {
      el = document.createElementNS('http://www.w3.org/2000/svg', 'line')
      el.setAttribute('stroke-width', '3')
      linesEl.append(el)
    } else {
      el = document.createElement('div')
      el.className = p.c.startsWith('cod') ? 'cod' : 'p ' + p.c.replace(/\b(hi|solid|ok|bad|off|hide|strike)\b/g, '').trim()
      el.style.zIndex = /\bwin\b/.test(p.c) ? 0 : 1
      el.style.transformOrigin = '0 0'
      if (p.s) el.style.transform = `scale(${p.s})`
      layerEl.append(el)
    }
    els.set(p.k, el)
    return el
  }
  // `scale` is the screen's scale (positions are final, the box is virtual and grows from its corner).
  const boxProps = (p) => ({ left: p.x, top: p.y, width: p.w, height: p.h, scale: p.s || 1 })
  const paint = (p) => {
    const s = look(p.c, T, p.w * p.h * (p.s || 1) ** 2)
    return p.l ? { stroke: /\bhi\b|\bsolid\b/.test(p.c) ? T.accent : T.line, opacity: s.op } : { backgroundColor: s.bg, color: s.fg, opacity: s.op, textDecoration: s.deco, boxShadow: s.shadow }
  }
  const content = (p) => p.html ?? p.t

  // A plot's svg exists from the start so its path can be traced when it enters.
  // (its first drawing, not the last: a piece that changes between screens is switched by the timeline.)
  const traced = new Set()
  for (const b of beats) for (const p of b.prims) if (/\bdraw\b/.test(p.c) && p.html && !traced.has(p.k)) { traced.add(p.k); make(p).innerHTML = p.html }
  const prev = (i) => new Map((i ? beats[i - 1].prims : []).map((p) => [p.k, p]))
  const first = new Set()
  // Elements exist for every key that ever appears; all start hidden.
  for (const b of beats) for (const p of b.prims) { make(p); }
  // An image's <img> exists from the start, so the Ken Burns zoom can target it when it is scheduled.
  const shown = new Set()
  for (const b of beats) for (const p of b.prims) if (/\bzoom\b/.test(p.c) && p.html && !shown.has(p.k)) { shown.add(p.k); els.get(p.k).innerHTML = p.html }
  for (const [k, el] of els) gsap.set(el, { opacity: 0 })

  titleEl.textContent = beats[0].title
  beats.forEach((b, i) => {
    // With a lead-in (the voice starts later than the video), the first beat enters like any other,
    // at the moment its voice starts: frame 0 shows the title and nothing else.
    // The first beat's pieces are already coming in as the voice starts (they finish entering with its first word).
    const t0 = i === 0 ? Math.max(0.12, lead - TRANSITION) : starts[i]
    const a = prev(i)
    const n = new Map(b.prims.map((p) => [p.k, p]))
    if (i === 0 && !lead) {
      // The first beat is fully drawn from the first frame.
      for (const p of b.prims) {
        const el = els.get(p.k)
        if (p.l) gsap.set(el, { attr: { x1: p.l[0], y1: p.l[1], x2: p.l[2], y2: p.l[3] }, ...paint(p) })
        else { if (!/\bzoom\b/.test(p.c)) el.innerHTML = content(p); gsap.set(el, { ...boxProps(p), ...paint(p) }) }
      }
      titleEl.textContent = b.title
      subEl.textContent = b.say
      return
    }
    const prevBeat = beats[i - 1]
    // A new screen: what was there leaves quickly and what comes in starts once it is gone, so two texts never overlap in mid-fade.
    const swap = Boolean(prevBeat && prevBeat.screen !== b.screen)
    const GONE = swap ? 0.2 : 0
    if (prevBeat && b.title !== prevBeat.title) tl.set(titleEl, { textContent: b.title }, t0)
    // The subtitle changes with the voice: the new line fades in, it does not snap.
    tl.set(subEl, { textContent: b.say, opacity: 0 }, i === 0 ? lead : t0)
    tl.to(subEl, { opacity: 1, duration: 0.18, ease: 'none' }, i === 0 ? lead : t0)
    const ranks = new Map() // how many of a piece's elements have entered so far, for the stagger
    for (const k of new Set([...a.keys(), ...n.keys()])) {
      const pa = a.get(k), pn = n.get(k)
      const el = els.get(k)
      if (pa && pn) {
        if (pn.l) {
          tl.to(el, { attr: { x1: pn.l[0], y1: pn.l[1], x2: pn.l[2], y2: pn.l[3] }, ...paint(pn), duration: TRANSITION, ease: EASE }, t0)
        } else {
          const moved = pa.x !== pn.x || pa.y !== pn.y || pa.w !== pn.w || pa.h !== pn.h || (pa.s || 1) !== (pn.s || 1)
          const looks = JSON.stringify(paint(pa)) !== JSON.stringify(paint(pn))
          // Cells that trade places along a row hop, one up and one down, instead of sliding through each other.
          const hop = moved && k.includes('#') && pa.y === pn.y && pa.x !== pn.x
          if (moved || looks) {
            const { top, ...sideways } = boxProps(pn)
            tl.to(el, { ...(moved ? (hop ? sideways : boxProps(pn)) : {}), ...paint(pn), duration: TRANSITION, ease: EASE }, t0)
          }
          if (hop) {
            const lift = pn.x > pa.x ? -HOP : HOP
            tl.to(el, { top: pn.y + lift, duration: TRANSITION / 2, ease: 'power2.out' }, t0)
            tl.to(el, { top: pn.y, duration: TRANSITION / 2, ease: 'power2.in' }, t0 + TRANSITION / 2)
          }
          if (content(pa) !== content(pn)) {
            const counted = countUp(content(pa), content(pn))
            if (counted) counted.forEach((text, n) => tl.set(el, { innerHTML: text }, t0 + (TRANSITION * (n + 1)) / counted.length))
            else tl.set(el, { innerHTML: content(pn) }, t0 + TRANSITION / 2)
          }
        }
      } else if (pn) {
        const look_ = paint(pn)
        if (pn.l) {
          // Lines and strokes are drawn: the dash runs from nothing to the whole length.
          const len = Math.hypot(pn.l[2] - pn.l[0], pn.l[3] - pn.l[1])
          tl.set(el, { attr: { x1: pn.l[0], y1: pn.l[1], x2: pn.l[2], y2: pn.l[3], 'stroke-dasharray': len, 'stroke-dashoffset': len }, ...look_ }, t0)
          tl.to(el, { attr: { 'stroke-dashoffset': 0 }, duration: TRANSITION, ease: 'power2.out' }, t0)
        } else {
          // What enters is formed by its nature: code and text are written, a plot is traced, boxes rise
          // and fade in, and the elements of one piece come in one after another.
          const owner = (pn.e ?? pn.k).split('.')[0]
          const order = ranks.get(owner) ?? 0
          ranks.set(owner, order + 1)
          const delay = Math.min(0.06 * order, 0.3) + GONE
          const written = /\bcod\b/.test(pn.c) || /\bout\b/.test(pn.c)
          const grows = /\bgrow\b/.test(pn.c)
          const counts = /\bcount\b/.test(pn.c) ? countUp(String(content(pn)).replace(NUMBER, '0'), String(content(pn))) : null
          tl.set(el, { ...(/\b(draw|zoom)\b/.test(pn.c) ? {} : { innerHTML: counts ? String(content(pn)).replace(NUMBER, '0') : content(pn) }), ...boxProps(pn), ...(grows ? { top: pn.y + pn.h * (pn.s || 1), height: 0 } : {}), top: grows ? pn.y + pn.h * (pn.s || 1) : written ? pn.y : pn.y + RISE, backgroundColor: look_.backgroundColor, color: look_.color, textDecoration: look_.textDecoration, ...(written ? { clipPath: 'inset(0 100% 0 0)', opacity: look_.opacity } : {}) }, t0 + delay)
          if (written) {
            tl.to(el, { clipPath: 'inset(0 0% 0 0)', duration: TRANSITION * 1.1, ease: 'none' }, t0 + delay)
          } else if (grows) {
            // A bar rises from its base to its height.
            tl.to(el, { opacity: look_.opacity, top: pn.y, height: pn.h, duration: TRANSITION * 1.4, ease: 'power2.out' }, t0 + delay)
          } else {
            tl.to(el, { opacity: look_.opacity, top: pn.y, duration: TRANSITION, ease: EASE }, t0 + delay)
          }
          if (counts) counts.forEach((text, n) => tl.set(el, { innerHTML: text }, t0 + delay + (TRANSITION * 1.4 * (n + 1)) / counts.length))
          if (/\bdraw\b/.test(pn.c)) {
            el.querySelectorAll('path').forEach((path, n) => {
              const len = path.getTotalLength()
              gsap.set(path, { strokeDasharray: len, strokeDashoffset: len })
              tl.to(path, { strokeDashoffset: 0, duration: TRANSITION * 2, ease: 'power1.inOut' }, t0 + delay + 0.1 + n * 0.15)
            })
          }
        }
      } else if (pa) {
        tl.to(el, { opacity: 0, duration: swap ? GONE : TRANSITION, ease: EASE }, t0)
      }
    }
  })
  // Ken Burns: an image's <img> scales from 1 to ~1.07 over the run of beats it stays on screen, once
  // per run, so seeking the paused timeline always shows the right scale.
  const enter = (i) => (i === 0 ? Math.max(0.12, lead - TRANSITION) : starts[i])
  const leave = (i) => (i + 1 < beats.length ? starts[i + 1] : total)
  for (const run of zoomRuns(beats)) {
    const img = els.get(run.key)?.querySelector('img')
    if (!img) continue
    const a = enter(run.from)
    const b = leave(run.to)
    gsap.set(img, { scale: 1, transformOrigin: '50% 50%' })
    if (b > a) tl.to(img, { scale: 1.07, duration: b - a, ease: 'none' }, a)
  }
  tl.to({}, { duration: total }, 0) // the timeline lasts as long as the video
  return tl
}

/** After the timeline exists: seek each beat's settled moment and list what does not fit. */
export function measureOverflow(root, tl, starts) {
  const found = []
  starts.forEach((t, i) => {
    tl.time(t + SETTLE, true)
    for (const el of root.querySelectorAll('.p, .cod')) {
      if (parseFloat(getComputedStyle(el).opacity) < 0.3) continue
      const r = el.getBoundingClientRect()
      // An image's <img> is scaled for the Ken Burns zoom and clipped by overflow:hidden, so its
      // scrollable area grows on purpose; only its box must stay in the safe area.
      const clip = el.classList.contains('image')
      const wide = clip ? false : el.scrollWidth > el.clientWidth + 2
      const high = clip ? false : el.scrollHeight > el.clientHeight + 6
      const out = r.right > FRAME.w - 20 || r.left < 0 || r.bottom > FRAME.h - 100
      if (wide || high || out) found.push({ beat: i + 1, text: (el.textContent || '').slice(0, 40), reason: wide ? 'its text is wider than its box' : high ? 'its text is taller than its box' : 'it leaves the safe area' })
    }
  })
  tl.time(0, true)
  return found
}

// How big text must be to read on a phone. The video is 1920 px wide; held upright on a 390 px phone
// it is shown at 390/1920 of its size, so a font of N px here is N x 0.203 px there.
export const PHONE = 390 / FRAME.w
export const MIN_TEXT = 28 // stage px (5.7 px at 390 px wide): the smallest text that carries content
export const MIN_FINE = 24 // credits and other fine print

/**
 * After the timeline exists: at each beat's settled moment, the text that is too small to read on a
 * phone and the pieces that overlap. Overlap is two things with text (or an image) whose boxes cross
 * by more than a few pixels without one holding the other; lines and arrowheads are meant to cross.
 */
export function measureLegibility(root, tl, starts) {
  const small = []
  const overlaps = []
  let min = Infinity
  starts.forEach((t, i) => {
    tl.time(t + SETTLE, true)
    const boxes = []
    for (const el of root.querySelectorAll('.p, .cod, #sub, #title')) {
      const style = getComputedStyle(el)
      if (parseFloat(style.opacity) < 0.3 || style.display === 'none') continue
      const r = el.getBoundingClientRect()
      if (r.width < 2 || r.height < 2) continue
      const image = el.classList.contains('image')
      const text = (el.textContent || '').trim()
      if (!text && !image) continue
      if (el.classList.contains('arrowhead') || el.classList.contains('plot') || el.classList.contains('dots')) continue
      // Layout boxes are scaled with a CSS transform from their corner: the real size is what is drawn.
      const factor = el.offsetHeight ? r.height / el.offsetHeight : 1
      if (text && !image) {
        const px = parseFloat(style.fontSize) * (factor || 1)
        const floor = el.classList.contains('fine') ? MIN_FINE : MIN_TEXT
        min = Math.min(min, px)
        if (px < floor - 0.5) small.push({ beat: i + 1, text: text.slice(0, 40), px: Math.round(px), phone: +(px * PHONE).toFixed(1), reason: `its text is ${Math.round(px)} px, under the ${floor} px that stays readable on a phone` })
      }
      // Bare text (no fill) occupies only where its words are; a box with a fill occupies all of it.
      let rect = r
      const bare = el.classList.contains('text') && !image && !/\bwin\b/.test(el.className)
      if (bare && el.firstChild) {
        const range = document.createRange()
        range.selectNodeContents(el)
        const t = range.getBoundingClientRect()
        if (t.width > 0 && t.height > 0) rect = t
      }
      boxes.push({ el, r: rect, text: text.slice(0, 30), image })
    }
    for (let a = 0; a < boxes.length; a++) {
      for (let b = a + 1; b < boxes.length; b++) {
        const x = boxes[a].r
        const y = boxes[b].r
        const w = Math.min(x.right, y.right) - Math.max(x.left, y.left)
        const h = Math.min(x.bottom, y.bottom) - Math.max(x.top, y.top)
        if (w <= 6 || h <= 6) continue
        const holds = (o, n) => o.left <= n.left + 2 && o.right >= n.right - 2 && o.top <= n.top + 2 && o.bottom >= n.bottom - 2
        if (holds(x, y) || holds(y, x)) continue
        overlaps.push({ beat: i + 1, text: `${boxes[a].text || 'image'} / ${boxes[b].text || 'image'}`, reason: `it overlaps another piece (${[x, y].map((q) => [q.left, q.top, q.width, q.height].map(Math.round).join(',')).join(' | ')})` })
      }
    }
  })
  tl.time(0, true)
  return { small, overlaps, minPx: Number.isFinite(min) ? Math.round(min) : null, minPhone: Number.isFinite(min) ? +(min * PHONE).toFixed(1) : null }
}
