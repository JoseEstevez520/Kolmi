import { z } from 'zod'
import { arrayOf, checks } from '../../../../check.js'
import { registerFills } from '../../../../engine/layout.js'
import { checkIcon, iconSvg } from '../../../../engine/icons.js'
import Image, { placeImage } from '../../../../pieces/image.js'
import { cells, drawCell } from './cell.js'

registerFills('Cell', 'Species')
const column = { x: 1085, w: 780, h: 735 }
const rows = () => z.array(z.array(z.string()))
const box = (k, e, x, y, w, h, t, c) => ({ k, e, x, y, w, h, t, c })
const icon = (e, value, x, y) => ({
  ...box(e + '.icon', e, x, y, 42, 42, '', 'round nofill'), html: iconSvg(value),
})

function checkRows(piece, list, min, max, fields, where, add, visit) {
  const format = '[' + fields.join(', ') + ']'
  const required = fields.filter(f => !f.endsWith('?')).length
  list = arrayOf(list)
  const seen = new Set()
  const { long } = checks(piece, where, add)
  if (list.length < min || list.length > max) add(where, `${piece}: use ${min} to ${max} entries ${format}`)
  list.forEach((row, i) => {
    if (!Array.isArray(row) || row.length < required || row.length > fields.length ||
        row.some((t, j) => typeof t !== 'string' || (j < required && !t.trim()))) {
      return add(where, `${piece}: entry ${i + 1} needs ${format}`)
    }
    const [id] = row
    if (seen.has(id)) add(where, `${piece}: the id "${id}" is used twice`)
    seen.add(id)
    long(id, 12, 'an id')
    visit(row, long)
  })
}

const Cell = {
  description: `Draw [id,label ≤16] parts. Ids by kind: ${Object.entries(cells).map(([k, v]) => k + ': ' + Object.keys(v).join(' ')).join('; ')}. Mark name.id.`,
  props: () => z.object({ kind: z.enum(['animal', 'plant', 'bacteria']), parts: rows() }),
  layout: drawCell,
  check({ kind, parts = [] }, where, add) {
    if (!Object.hasOwn(cells, kind)) return add(where, 'Cell: choose animal, plant or bacteria')
    checkRows('Cell', parts, 1, 8, ['id', 'label'], where, add, ([id, label], long) => {
      if (!Object.hasOwn(cells[kind], id)) add(where, `Cell: unknown ${kind} part "${id}". Choose from ${Object.keys(cells[kind]).join(', ')}`)
      long(label, 16, 'a label')
    })
  },
  example: 'Cell("plant", [["wall","Wall"],["chloroplast","Chloroplast"]])',
}

// The shaft and two strokes of a chevron are all traced by the stage.
function arrow(key, x, y, length, down) {
  const point = (a, b) => down ? [x + b, y + a] : [x + a, y + b]
  return [0, -1, 1].map(side => ({
    k: key + ':' + side, e: null, c: '',
    l: [...point(side ? length - 9 : 0, side * 8), ...point(length, 0)],
  }))
}

const Process = {
  description: 'Chain of 2–6 [id,label ≤18,detail? ≤28,icon?]. Mark name.id. Up to 3 input/output tags each, ≤12.',
  props: () => z.object({ steps: rows(), inputs: z.array(z.string()).optional(), outputs: z.array(z.string()).optional() }),
  layout(name, { steps = [], inputs = [], outputs = [] }, y, B = column) {
    const prims = []
    const n = steps.length
    const slot = (B.w + 52) / n - 52
    // Choose the direction at full size. The engine can then scale down to fit long labels.
    const fullSlot = (B.w * 735 / (B.h ?? 735) + 52) / n - 52
    const across = B.w / (B.h ?? 735) > 1.4 && steps.every(([, label = '', detail = '']) =>
      fullSlot >= Math.max(130, label.length * 19 + 40, detail.length * 16 + 40))
    const compact = !across && n === 6 && inputs.length && outputs.length
    const gap = across ? 52 : compact ? 22 : 26
    const w = across ? slot : B.w
    const detail = steps.some(s => s[2])
    const icons = steps.some(s => s[3])
    const h = across ? 90 + (icons ? 48 : 0) + (detail ? 44 : 0) : detail ? (compact ? 78 : 88) : 62
    const tagHeight = compact ? 72 : 76
    const top = y + (inputs.length ? tagHeight : 0)
    const bottom = top + (across ? h : n * (h + gap) - gap)
    function tags(values, input) {
      if (!values.length) return
      const key = name + (input ? ':in' : ':out')
      const width = Math.min(B.w / values.length, Math.max(...values.map(t => t.length * 17 + 56)))
      const x = input ? B.x : B.x + B.w - w
      const mid = x + w / 2
      const start = Math.max(B.x, Math.min(mid - width * values.length / 2, B.x + B.w - width * values.length))
      values.forEach((t, i) => prims.push(box(key + i, null, start + i * width + 5, input ? y : bottom + tagHeight - 46, width - 10, 46, t, 'pill small center')))
      prims.push(...arrow(key, mid, input ? top - 26 : bottom + 4, 22, true))
    }
    tags(inputs, true)
    steps.forEach(([id, label, text, glyph], i) => {
      const e = name + '.' + id
      const x = B.x + (across ? i * (w + gap) : 0)
      const cy = top + (across ? 0 : i * (h + gap))
      if (i) prims.push(...arrow(e, across ? x - gap + 6 : x + w / 2, across ? cy + h / 2 : cy - gap + 4, gap - (across ? 12 : 8), !across))
      prims.push(box(e + '.card', e, x, cy, w, h, '', 'box card'))
      if (glyph) prims.push(icon(e, glyph, across ? x + w / 2 - 21 : x + 14, across ? cy + 14 : cy + h / 2 - 21))
      const inset = !across && icons ? 60 : 12
      const line = cy + (h + (across && icons ? 48 : 0) - (text ? 78 : 42)) / 2
      const c = 'text nofill' + (across ? ' center' : '')
      prims.push(box(e + '.label', e, x + inset, line, w - inset - 12, 42, label, c))
      if (text) prims.push(box(e + '.detail', e, x + inset, line + 42, w - inset - 12, 36, text, c + ' small muted'))
    })
    tags(outputs, false)
    return { prims, height: bottom - y + (outputs.length ? tagHeight : 0) }
  },
  check({ steps = [], inputs = [], outputs = [] }, where, add) {
    checkRows('Process', steps, 2, 6, ['id', 'label', 'detail?', 'icon?'], where, add, ([, label, detail, glyph], long) => {
      long(label, 18, 'a label')
      long(detail, 28, 'a detail')
      checkIcon(glyph, where, add, 'Process')
    })
    const { long, count } = checks('Process', where, add)
    for (const list of [inputs, outputs]) {
      count(list, 3, 'tags')
      arrayOf(list).forEach(t => long(t, 12, 'a tag'))
    }
  },
  example: 'Process([["light","Capture light","","zap"],["sugar","Build sugars"]],["Water","CO₂"],["Oxygen","Sugars"])',
}

const Versus = {
  description: 'Compare 2–6 [id,feature,left,right] rows, ≤20 per cell. Mark name.id.',
  props: () => z.object({ leftTitle: z.string(), rightTitle: z.string(), rows: rows() }),
  layout(name, { leftTitle, rightTitle, rows = [] }, y, B = column) {
    const w = B.w / 3
    const prims = [leftTitle, rightTitle].map((t, i) =>
      box(name + ':head' + i, null, B.x + w * (i + 1) + 5, y, w - 10, 68, t, 'center ' + (i ? 'ok' : 'hi')))
    rows.forEach(([id, ...cells], i) => {
      const e = name + '.' + id
      const top = y + 80 + i * 80
      prims.push(box(e + '.card', e, B.x, top, B.w, 70, '', i % 2 ? 'card' : 'card win'))
      cells.forEach((t, j) => prims.push(box(e + '.' + j, e, B.x + j * w + 10, top, w - 20, 70, t, 'text nofill' + (j ? ' center' : ' muted'))))
    })
    return { prims, height: 70 + rows.length * 80 }
  },
  check({ leftTitle, rightTitle, rows = [] }, where, add) {
    const { long } = checks('Versus', where, add)
    for (const t of [leftTitle, rightTitle]) long(t, 20, 'a title')
    checkRows('Versus', rows, 2, 6, ['id', 'feature', 'left', 'right'], where, add, ([, ...cells]) => cells.forEach(t => long(t, 20, 'a cell')))
  },
  example: 'Versus("Animal","Plant",[["wall","Cell wall","Absent","Present"],["fuel","Storage","Glycogen","Starch"]])',
}

const Species = {
  description: 'Given image id, common and scientific names, optional 2–4 [id,text ≤32,icon?] facts. Mark name.id.',
  props: () => z.object({ image: z.string(), name: z.string(), latin: z.string().optional(), facts: rows().optional() }),
  layout(name, { image, name: common, latin, facts = [] }, y, B = column) {
    const h = B.h ?? 735
    const w = Math.min(B.w * .58, Math.max(B.w * .43, (common?.length ?? 0) * 34 + 20, (latin?.length ?? 0) * 18 + 20,
      ...facts.map(([, t, glyph]) => (t?.length ?? 0) * 18 + (glyph ? 88 : 42))))
    const pic = placeImage(name + '@' + image, image, '', B.x, y, B.w - w - 48, h)
    pic.prims[0].e = name + '.photo'
    for (const p of pic.prims) p.y += (h - pic.height) / 2
    const prims = pic.prims
    const x = B.x + B.w - w
    let top = y + (h - 80 - (latin ? 48 : 0) - (facts.length ? 24 + facts.length * 76 : 0)) / 2
    prims.push(box(name + ':name', null, x, top, w, 80, common, 'text big'))
    top += 80
    if (latin) {
      prims.push(box(name + ':latin', null, x, top, w, 48, latin, 'text muted'))
      top += 48
    }
    facts.forEach(([id, text, glyph], i) => {
      const e = name + '.' + id
      const cy = top + 24 + i * 76
      prims.push(box(e + '.card', e, x, cy, w, 66, '', 'card box'))
      if (glyph) prims.push(icon(e, glyph, x + 12, cy + 12))
      const inset = glyph ? 60 : 14
      prims.push(box(e + '.text', e, x + inset, cy, w - inset - 14, 66, text, 'text nofill'))
    })
    return { prims, height: Math.max(h, pic.height) }
  },
  check({ image, name, latin, facts }, where, add, ctx) {
    Image.check({ id: image }, where, (_, msg) => add(where, msg.replace(/^Image:/, 'Species:')), ctx)
    const { long } = checks('Species', where, add)
    if (typeof name !== 'string' || !name.trim()) add(where, 'Species: give the common name')
    long(name, 24, 'a name')
    long(latin, 36, 'a scientific name')
    if (facts) checkRows('Species', facts, 2, 4, ['id', 'text', 'icon?'], where, add, ([, t, glyph], long) => {
      long(t, 32, 'a fact')
      checkIcon(glyph, where, add, 'Species')
    })
  },
  example: 'Species("file:1","Sunflower","Helianthus annuus",[["leaf","Broad leaves"],["head","Many tiny flowers"]])',
}

export default {
  name: 'biology',
  summary: 'cells, processes, comparisons and species',
  parts: { Cell, Process, Versus, Species },
  example: `root = Video("Plants",[a,b,c,d])
a = Screen("Plant cell",[one])
cell = ${Cell.example}
one = Beat("Chloroplasts capture light.",[cell],0,{"cell.chloroplast":"solid"})
b = Screen("Photosynthesis",[two])
p = ${Process.example}
two = Beat("Light powers sugar production.",[p])
c = Screen("Storage",[three])
v = ${Versus.example}
three = Beat("Plants store starch.",[v],0,{"v.fuel":"hi"})
d = Screen("Sunflower",[four])
flower = ${Species.example}
four = Beat("Broad leaves collect sunlight.",[flower],0,{"flower.leaf":"solid"})`,
}
