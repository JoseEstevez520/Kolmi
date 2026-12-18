import { z } from 'zod'

// STUB: the biology set (a drawn cell with parts lit one by one, a process of steps, an animal-vs-plant
// comparison, a species card) replaces this file. One trivial part so the registry stays valid meanwhile.
const Process = {
  description: 'Steps of a process in order: [id, label] pairs. Element ids are "name.<id>".',
  props: () => z.object({ steps: z.array(z.array(z.string())) }),
  layout: (name, { steps = [] }, y, B = { x: 1085, w: 780 }) => ({
    prims: steps.map(([id, label], i) => ({ k: `${name}.${id}`, e: `${name}.${id}`, x: B.x, y: y + i * 76, w: B.w, h: 62, t: label, c: 'item' })),
    height: Math.max(0, steps.length * 76 - 14),
  }),
  check: () => {},
}

export default {
  name: 'biology',
  summary: 'living things: cells, processes, species',
  parts: { Process },
  example: `root = Video("Photosynthesis", [s])
s = Screen("Steps", [b1])
p = Process([["light", "Light arrives"], ["sugar", "Sugar is made"]])
b1 = Beat("Light arrives and sugar is made.", [p])`,
}
