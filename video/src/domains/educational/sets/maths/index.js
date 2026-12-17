import { z } from 'zod'
import { h } from 'vue'
import { Chart } from 'elastic-ui'
import { LIMITS as L } from '../../../../catalog/limits.js'
import { arrayOf, checks } from '../../../../check.js'
import { evaluate, parseExpression } from './expression.js'

// A subject's set, one module, everything in one place (see programming/index.js for the
// part contract). The registry (../index.js) lists it; the Plot's expression is the one thing
// a part's check needs beyond the shared helpers, so it lives beside the set in expression.js.

const Equation = {
  description: `A derivation: one equation per line, each the result of the one before, in plain Unicode (x², √, ÷). Up to ${L.equationLines} lines of ${L.equationColumns} characters. Lines appear one by one.`,
  props: () => z.object({ lines: z.array(z.string().max(L.equationColumns)) }),
  render: ({ lines }) =>
    // Lines are separate elements so the timeline can show a derivation one step at a time.
    h('div', { class: 'equation' }, arrayOf(lines).map((line) => h('div', { class: 'equation-line', 'data-step': '' }, String(line)))),
  check: (props, where, add) => {
    const { long, count } = checks('Equation', where, add)
    count(props.lines, L.equationLines, 'lines')
    arrayOf(props.lines).forEach((x) => long(x, L.equationColumns, 'a line'))
  },
}

const Plot = {
  description:
    'The graph of a function of x. The expression uses x, numbers, + - * / ^, parentheses and sin, cos, tan, sqrt, abs, exp, ln, pi. The app computes the points.',
  props: () =>
    z.object({
      expression: z.string().max(60),
      from: z.number(),
      to: z.number(),
      label: z.string().max(L.label).describe('What it shows, such as "y = x²"'),
    }),
  render: ({ expression = '', from = -5, to = 5, label = '' }) => {
    const points = []
    for (let i = 0; i <= 60; i++) {
      const x = from + ((to - from) * i) / 60
      const y = evaluate(expression, x)
      if (Number.isFinite(y)) points.push({ x: Number(x.toFixed(4)), y: Number(y.toFixed(4)) })
    }
    return h(Chart, { series: [{ name: label, points }], variant: 'line', label, height: 360, class: 'video-chart' })
  },
  check: (props, where, add) => {
    const { long } = checks('Plot', where, add)
    long(props.label, L.label, 'the label')
    if (!(typeof props.from === 'number' && typeof props.to === 'number' && props.from < props.to)) {
      add(where, 'Plot: from must be less than to')
    }
    try {
      parseExpression(props.expression)
    } catch (error) {
      add(where, `Plot: ${error.message}`)
    }
  },
}

export default {
  name: 'maths',
  summary: 'equations and functions',
  parts: { Equation, Plot },
  example: `root = Video("Completing the square", [intro, steps])
intro = Scene("We rewrite a quadratic so that its minimum can be read at once.", [Heading("Completing the square")])
steps = Scene("Half of the middle coefficient, squared, is added and subtracted. Then the first three terms form a perfect square.", [Equation(["x² + 6x + 5", "x² + 6x + 9 − 9 + 5", "(x + 3)² − 4"]), Plot("(x+3)^2-4", -7, 1, "y = (x + 3)² − 4")])`,
}
