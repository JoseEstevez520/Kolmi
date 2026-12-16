import { computed, inject, reactive, ref, watchEffect } from 'vue'
import { markExerciseSolved, usedAssistant } from '../../lib/routeContext.js'
import { postResult } from '../../lib/routes.js'

// What the blocks of a page share with the reader that holds them: which are open, which exercises
// are solved, and where a result is sent. A block that closes what follows is a *gate*: the blocks
// after it stay out of the page until its exercise is done.
export const READER = Symbol('route-reader')
export const GATE = Symbol('route-gate')

export function createReader({ pageId, solved }) {
  const blocks = reactive([])
  const completed = ref(false)

  function register({ id, title, gate, optional = false, steps = 1 }) {
    const entry = reactive({
      id,
      title,
      steps, // how many steps a scene has, and the one it is on
      step: 0,
      gate, // { id, total } or null
      optional, // an exercise that is there to reinforce: it does not close what follows
      index: blocks.length,
      done: !!gate && solved.has(gate.id),
      attempted: false,
      count: 0,
      el: null,
    })
    blocks.push(entry)
    return entry
  }

  const isOpen = (index) => blocks.slice(0, index).every((b) => !b.gate || b.done || b.optional)
  // The exercises the page asks for: an optional one is done or not, and nothing waits on it.
  const gates = computed(() => blocks.filter((b) => b.gate && !b.optional))
  const gatesDone = computed(() => gates.value.length > 0 && gates.value.every((b) => b.done))

  // The browser decides if it was right; the server only keeps the count. A failed send must not
  // get in the way of studying, so it is dropped.
  function report(exerciseId, correct) {
    postResult({ pageId, exerciseId, correct, usedAssistant: usedAssistant(exerciseId) }).catch(() => {})
    if (correct) markExerciseSolved(exerciseId)
  }

  // Reactive as a whole, so `completed`, `gates` and `gatesDone` read as plain values.
  return reactive({ pageId, blocks, completed, register, isOpen, gates, gatesDone, report })
}

export function useReader() {
  return inject(READER)
}

// What an exercise inside a gate calls: its progress, its mistakes and its end.
export function useGate() {
  return inject(GATE, null)
}

export function shuffle(list) {
  const out = [...list]
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1))
    ;[out[i], out[j]] = [out[j], out[i]]
  }
  return out
}

// An exercise publishes its expected answer for the block's "show solution" control. It is
// rebuilt when the current round changes; the block decides whether to show it.
export function useSolution(build) {
  const gate = useGate()
  if (!gate?.setSolution) return
  watchEffect(() => gate.setSolution(typeof build === 'function' ? build() : build))
}
