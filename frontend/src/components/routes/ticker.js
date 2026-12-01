import { onBeforeUnmount, ref, watch } from 'vue'
import { reducedMotion } from './scroll.js'

// A figure that plays on its own while `active` is true: counts 0…count-1 and starts over, with
// a longer rest at the end. With reduced motion it stays on the last frame.
export function useTicker(active, count, { ms = 1100, rest = 2 } = {}) {
  const tick = ref(0)
  let timer = null
  const stop = () => clearInterval(timer)
  watch(
    active,
    (on) => {
      stop()
      if (!on) return (tick.value = 0)
      if (reducedMotion()) return (tick.value = count - 1)
      let n = 0
      tick.value = 0
      timer = setInterval(() => {
        n = (n + 1) % (count + rest)
        tick.value = Math.min(n, count - 1)
      }, ms)
    },
    { immediate: true },
  )
  onBeforeUnmount(stop)
  return tick
}
