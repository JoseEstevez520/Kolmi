import { nextTick } from 'vue'
import { motionOn } from './motion.js'

// Moving between Explore views with the View Transition API: the element named here morphs into
// whatever takes the same name after `update`. Where the API is missing, or animations are off,
// the update just happens. Resolves once the screen has been updated, so whatever changes it
// next doesn't race the update.
export const ZOOM_NAME = 'explore-door'

export function zoom(update, { from = null, to = null } = {}) {
  if (!motionOn.value || !document.startViewTransition) {
    update()
    return Promise.resolve()
  }
  const named = []
  const name = (element) => {
    if (!element) return
    element.style.viewTransitionName = ZOOM_NAME
    named.push(element)
  }
  const clear = () => {
    for (const element of named.splice(0)) element.style.viewTransitionName = ''
  }
  name(from)
  const transition = document.startViewTransition(async () => {
    clear()
    update()
    // Twice: the view's renderer draws one tick after the view itself.
    await nextTick()
    await nextTick()
    name(to?.())
  })
  transition.finished.then(clear, clear)
  return transition.updateCallbackDone.catch(() => {})
}
