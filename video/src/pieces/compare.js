import { z } from 'zod'

// Two sides set against each other: before and after, wrong and right, option A and option B.
// Written from scratch (Table is two columns but not a comparison; elastic-ui has no stage-drawable
// equivalent). Side by side in a wide region, stacked in the narrow column beside code.
const LIMITS = { rows: [1, 5], row: 22, title: 16 }
const ROW = 76

export default {
  description: `Two sides compared: Compare(leftTitle, left, rightTitle, right, tone?), each side 1 to ${LIMITS.rows[1]} short lines of at most ${LIMITS.row} characters, titles at most ${LIMITS.title}; tone "fix" tints left as wrong and right as right. Ids "name.l0", "name.r0" for lines, "name.left", "name.right" for titles.`,
  props: () =>
    z.object({
      leftTitle: z.string(),
      left: z.array(z.string()),
      rightTitle: z.string(),
      right: z.array(z.string()),
      tone: z.enum(['versus', 'fix']).optional(),
    }),
  layout(name, { leftTitle = '', left = [], rightTitle = '', right = [], tone = 'versus' }, y, B = { x: 1085, w: 780 }) {
    const wide = B.w > 900
    const rows = Math.max(left.length, right.length)
    const panelW = wide ? (B.w - 90) / 2 : B.w
    const panelH = 86 + rows * ROW + 14
    const prims = []
    const panel = (side, x, top, title, lines, state) => {
      prims.push({ k: `${name}.${side}.panel`, e: `${name}.${side === 'l' ? 'left' : 'right'}`, x, y: top, w: panelW, h: panelH, t: '', c: 'win' })
      prims.push({ k: `${name}.${side}.title`, e: `${name}.${side === 'l' ? 'left' : 'right'}`, x: x + 24, y: top + 14, w: panelW - 48, h: 60, t: title, c: 'text eq' })
      lines.forEach((t, i) =>
        prims.push({ k: `${name}#${side}${t}`, e: `${name}.${side}${i}`, x: x + 24, y: top + 86 + i * ROW, w: panelW - 48, h: 62, t, c: `item${state ? ' ' + state : ''}` }),
      )
    }
    const bad = tone === 'fix' ? 'bad' : ''
    const ok = tone === 'fix' ? 'ok' : ''
    if (wide) {
      panel('l', B.x, y, leftTitle, left, bad)
      panel('r', B.x + panelW + 90, y, rightTitle, right, ok)
      prims.push({ k: `${name}.badge`, e: null, x: B.x + panelW + 10, y: y + panelH / 2 - 30, w: 70, h: 60, t: tone === 'fix' ? '→' : 'vs', c: 'text center eq muted' })
      return { prims, height: panelH }
    }
    panel('l', B.x, y, leftTitle, left, bad)
    panel('r', B.x, y + panelH + 40, rightTitle, right, ok)
    prims.push({ k: `${name}.badge`, e: null, x: B.x + B.w / 2 - 35, y: y + panelH - 4, w: 70, h: 44, t: tone === 'fix' ? '↓' : 'vs', c: 'text center eq muted' })
    return { prims, height: panelH * 2 + 40 }
  },
  check(props, where, add) {
    for (const [side, key, title] of [['left', 'left', props.leftTitle], ['right', 'right', props.rightTitle]]) {
      const lines = props[key] ?? []
      if (lines.length < LIMITS.rows[0] || lines.length > LIMITS.rows[1]) add(where, `Compare: ${lines.length} lines on the ${side}; between ${LIMITS.rows[0]} and ${LIMITS.rows[1]}`)
      lines.forEach((t) => { if (t.length > LIMITS.row) add(where, `Compare: a line is ${t.length} characters; at most ${LIMITS.row}`) })
      if ((title ?? '').length > LIMITS.title) add(where, `Compare: the ${side} title is ${title.length} characters; at most ${LIMITS.title}`)
    }
  },
  example: `root = Video("Suma de fracciones", [s])
s = Screen("Un error típico", [b1, b2, b3])
versus = Compare("Mal", ["1/2 + 1/3", "= 2/5", "suma los de abajo"], "Bien", ["1/2 + 1/3", "= 3/6 + 2/6", "= 5/6"], "fix")
b1 = Beat("Muchos suman también los denominadores.", [versus])
b2 = Beat("Así 1/2 más 1/3 daría dos quintos, que es menos que un medio.", [], 0, {"l1": "solid"})
b3 = Beat("Lo correcto es buscar un denominador común y sumar solo arriba.", [], 0, {"r1": "solid", "r2": "solid"})`,
}
