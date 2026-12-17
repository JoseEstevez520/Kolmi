import { h } from 'vue'
import { Chart } from 'elastic-ui'
import { renderer } from '../core.js'
import { evaluate } from './expression.js'

const list = (v) => (Array.isArray(v) ? v : [])

export const mathsRenderers = {
  // Lines are separate elements so the timeline can show a derivation one step at a time.
  Equation: renderer(({ lines }) =>
    h('div', { class: 'equation' }, list(lines).map((line) => h('div', { class: 'equation-line', 'data-step': '' }, String(line)))),
  ),
  Plot: renderer(({ expression = '', from = -5, to = 5, label = '' }) => {
    const points = []
    for (let i = 0; i <= 60; i++) {
      const x = from + ((to - from) * i) / 60
      const y = evaluate(expression, x)
      if (Number.isFinite(y)) points.push({ x: Number(x.toFixed(4)), y: Number(y.toFixed(4)) })
    }
    return h(Chart, { series: [{ name: label, points }], variant: 'line', label, height: 360, class: 'video-chart' })
  }),
}
