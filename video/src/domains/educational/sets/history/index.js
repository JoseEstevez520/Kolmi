import { z } from 'zod'

// STUB: replaced by the history set (Era, Figure, Chronicle, Quote).
const Quote = {
  description: 'A short text of the time and who said or wrote it.',
  props: () => z.object({ text: z.string(), by: z.string() }),
  layout: (name, { text = '', by = '' }, y, B = { x: 1085, w: 780 }) => ({
    prims: [{ k: name, e: name, x: B.x, y, w: B.w, h: 120, t: `${text} — ${by}`, c: 'item' }],
    height: 120,
  }),
  check: () => {},
}

export default {
  name: 'history',
  summary: 'eras, people and sources',
  parts: { Quote },
  example: `root = Video("Caesar", [s])
s = Screen("A line", [b1])
q = Quote("I came, I saw, I conquered.", "Julius Caesar")
b1 = Beat("Caesar summed up a campaign in three words.", [q])`,
}
