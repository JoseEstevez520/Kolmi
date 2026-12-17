import { z } from 'zod'
import { LIMITS as L } from '../../../../catalog/limits.js'
import { evaluate, parseExpression } from './expression.js'

// Maths: a derivation that appears line by line, and the graph of a function. Marks reveal and
// light lines: "hide" keeps a line out until its beat, "solid" lights the one being talked about.

const Equation = {
  description: `A derivation: one equation per line in plain Unicode (x², √, ÷), each the result of the one before. Element ids are "name.0", "name.1"... Mark the lines not yet said "hide" and light the current one "solid". Up to 5 lines of 28 characters.`,
  props: () => z.object({ lines: z.array(z.string()) }),
  layout: (name, { lines = [] }, y, B = { x: 1085, w: 780 }) => ({
    prims: lines.map((l, i) => ({ k: `${name}.${i}`, e: `${name}.${i}`, x: B.x, y: y + i * 92, w: B.w, h: 80, t: l, c: 'box mono center eq' })),
    height: lines.length * 92 - 12,
  }),
  check(props, where, add) {
    const lines = props.lines ?? []
    if (lines.length > 5) add(where, `Equation: ${lines.length} lines; at most 5`)
    lines.forEach((x) => { if (String(x).length > 28) add(where, `Equation: a line is ${String(x).length} characters; at most 28`) })
  },
}

const PLOT = { w: 780, h: 380, pad: 40 }

const Plot = {
  description: 'The graph of a function of x with its axes. The expression uses x, numbers, + - * / ^, parentheses and sin, cos, tan, sqrt, abs, exp, ln, pi. Write every multiplication with * (2*x, not 2x). The app computes the points.',
  props: () =>
    z.object({ expression: z.string(), from: z.number(), to: z.number(), label: z.string().describe('What it shows, such as "y = x²"') }),
  layout(name, { expression = '', from = -5, to = 5, label = '' }, y, B = { x: 1085, w: 780 }) {
    const pts = []
    for (let i = 0; i <= 80; i++) {
      const x = from + ((to - from) * i) / 80
      const v = evaluate(expression, x)
      if (Number.isFinite(v)) pts.push([x, v])
    }
    const ys = pts.map((p) => p[1])
    const lo = Math.min(0, ...ys), hi = Math.max(0, ...ys)
    const sx = (x) => PLOT.pad + ((x - from) / (to - from)) * (PLOT.w - 2 * PLOT.pad)
    const sy = (v) => PLOT.h - PLOT.pad - ((v - lo) / (hi - lo || 1)) * (PLOT.h - 2 * PLOT.pad)
    const path = pts.map((p, i) => `${i ? 'L' : 'M'}${sx(p[0]).toFixed(1)},${sy(p[1]).toFixed(1)}`).join(' ')
    const axisX = sy(0), axisY = from <= 0 && to >= 0 ? sx(0) : PLOT.pad
    const svg = `<svg width="${PLOT.w}" height="${PLOT.h}" viewBox="0 0 ${PLOT.w} ${PLOT.h}"><line x1="${PLOT.pad}" y1="${axisX}" x2="${PLOT.w - PLOT.pad}" y2="${axisX}" stroke="var(--v-line)" stroke-width="3"/><line x1="${axisY}" y1="${PLOT.pad}" x2="${axisY}" y2="${PLOT.h - PLOT.pad}" stroke="var(--v-line)" stroke-width="3"/><path d="${path}" fill="none" stroke="var(--v-accent)" stroke-width="6" stroke-linecap="round"/></svg>`
    return {
      prims: [
        { k: `${name}.label`, e: `${name}.label`, x: B.x, y, w: B.w, h: 50, t: label, c: 'text mono muted' },
        { k: name, e: name, x: B.x + (B.w - PLOT.w) / 2, y: y + 56, w: PLOT.w, h: PLOT.h, html: svg, t: label, c: 'plot draw' },
      ],
      height: 56 + PLOT.h,
    }
  },
  check(props, where, add) {
    if (!(typeof props.from === 'number' && typeof props.to === 'number' && props.from < props.to)) add(where, 'Plot: from must be less than to')
    try {
      parseExpression(props.expression)
    } catch (error) {
      add(where, `Plot: ${error.message}`)
    }
    if (String(props.label ?? '').length > L.label) add(where, `Plot: the label is longer than ${L.label} characters`)
  },
}

export default {
  name: 'maths',
  summary: 'equations and functions',
  parts: { Equation, Plot },
  example: `root = Video("Completing the square", [s])
s = Screen("x² + 6x + 5", [b1, b2, b3])
steps = Equation(["x² + 6x + 5", "x² + 6x + 9 − 9 + 5", "(x + 3)² − 4"])
graph = Plot("(x+3)^2-4", -7, 1, "y = (x + 3)² − 4")
b1 = Beat("We start from a quadratic.", [steps], [], {"steps.1": "hide", "steps.2": "hide", "steps.0": "solid"})
b2 = Beat("Add and subtract nine to build a perfect square.", [steps], [], {"steps.2": "hide", "steps.1": "solid"})
b3 = Beat("Now the minimum can be read at once.", [steps, graph], [], {"steps.2": "solid"})`,
}
