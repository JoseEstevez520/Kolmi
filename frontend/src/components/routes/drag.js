import { onBeforeUnmount, ref } from 'vue'

// Dragging with the pointer (mouse, finger or pen) for the exercises that move pieces around.
// Call `begin(event, id)` from `pointerdown` on a piece; while it is dragged it follows the pointer
// (`style(id)`), the target under it is `over`, and on release `onDrop(id, target)` is called with
// the `data-drop` value of what is under the pointer, or null. A piece that is only clicked is not
// touched, so clicks keep working. With the mouse a drag starts after a few pixels; with a finger it
// starts after a short hold, so that touching a piece to scroll the page still scrolls.
const MOVE = 5 // pixels before a mouse drag starts
const HOLD = 180 // milliseconds a finger has to rest before a drag starts
const SLIP = 10 // pixels a finger may move during the hold before it counts as a scroll

export function useDrag({ onDrop }) {
  const active = ref(null) // { id, dx, dy, over }
  let pending = null
  let timer = 0
  let swallow = false

  const targetAt = (x, y) =>
    document.elementsFromPoint(x, y).find((el) => el.dataset?.drop && !el.closest('[data-dragging]'))?.dataset.drop ?? null
  const keepStill = (e) => e.cancelable && e.preventDefault()

  function listen() {
    window.addEventListener('pointermove', move)
    window.addEventListener('pointerup', up)
    window.addEventListener('pointercancel', abort)
  }
  function clean() {
    clearTimeout(timer)
    window.removeEventListener('pointermove', move)
    window.removeEventListener('pointerup', up)
    window.removeEventListener('pointercancel', abort)
    window.removeEventListener('touchmove', keepStill)
    pending = null
  }
  function begin(e, id) {
    if (e.button > 0 || active.value || pending) return
    pending = { id, pid: e.pointerId, x0: e.clientX, y0: e.clientY, touch: e.pointerType === 'touch' }
    listen()
    if (pending.touch) timer = setTimeout(() => pending && lift(), HOLD)
  }
  function lift() {
    active.value = { id: pending.id, pid: pending.pid, x0: pending.x0, y0: pending.y0, dx: 0, dy: 0, over: null }
    if (pending.touch) window.addEventListener('touchmove', keepStill, { passive: false })
    pending = null
  }
  function move(e) {
    const cur = pending ?? active.value
    if (!cur || e.pointerId !== cur.pid) return
    if (pending) {
      const d = Math.hypot(e.clientX - pending.x0, e.clientY - pending.y0)
      if (pending.touch) return d > SLIP ? clean() : undefined
      if (d < MOVE) return
      lift()
    }
    const a = active.value
    a.dx = e.clientX - a.x0
    a.dy = e.clientY - a.y0
    a.over = targetAt(e.clientX, e.clientY)
  }
  function up(e) {
    const a = active.value
    if (!a || e.pointerId !== a.pid) return clean()
    const target = targetAt(e.clientX, e.clientY)
    clean()
    active.value = null
    onDrop(a.id, target)
    swallow = true // the click that follows a drag is not a click
    setTimeout(() => (swallow = false))
  }
  function abort() {
    clean()
    active.value = null
  }
  onBeforeUnmount(abort)

  return {
    begin,
    // True once, right after a drag has ended: put it first in a click handler.
    swallowClick: () => swallow,
    is: (id) => active.value?.id === id,
    over: (target) => active.value?.over === target,
    get busy() {
      return !!active.value
    },
    // Where a piece being dragged is drawn; nothing for the others.
    style: (id) => {
      const a = active.value
      return a?.id === id ? { transform: `translate(${a.dx}px, ${a.dy}px) scale(1.04)`, transition: 'none' } : undefined
    },
  }
}
