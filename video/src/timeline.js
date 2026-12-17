import gsap from 'gsap'

// The HyperFrames timeline of a lesson. The scenes' start and length come from the measured
// narration clips (scene i speaks from `start` for `duration` seconds); inside a scene each part
// is revealed when its sentence starts: `cues` are the sentences' start times, in seconds from
// the scene's start. With fewer sentences than parts, the parts are spread over the first 80%
// of the scene. A derivation's lines (`data-step`) share the part's time until the next one.
export function buildTimeline(root, timing) {
  const scenes = [...root.querySelectorAll('[data-scene]')]
  if (scenes.length !== timing.length) {
    throw new Error(`The plan has ${scenes.length} scenes but ${timing.length} timings`)
  }
  const tl = gsap.timeline({ paused: true })
  let total = 0
  scenes.forEach((scene, i) => {
    const { start, duration, cues = [] } = timing[i]
    const parts = [...scene.querySelectorAll(':scope > [data-part]')]
    tl.set(scene, { autoAlpha: 0 }, 0)
    tl.set(scene, { autoAlpha: 1 }, start)
    if (i < scenes.length - 1) tl.set(scene, { autoAlpha: 0 }, start + duration)
    const at = parts.map((_, j) => start + Math.min(duration, cues.length >= parts.length ? cues[j] : (duration * 0.8 * j) / parts.length))
    parts.forEach((part, j) => {
      tl.fromTo(part, { autoAlpha: 0, y: 16 }, { autoAlpha: 1, y: 0, duration: 0.35, ease: 'power2.out' }, at[j])
      const steps = [...part.querySelectorAll('[data-step]')]
      if (steps.length) {
        const until = j + 1 < parts.length ? at[j + 1] : start + duration
        const span = Math.max(0.5, until - at[j] - 0.4)
        steps.forEach((step, k) => {
          tl.fromTo(step, { autoAlpha: 0 }, { autoAlpha: 1, duration: 0.3 }, at[j] + (span * k) / steps.length)
        })
      }
    })
    total = Math.max(total, start + duration)
  })
  tl.to({}, { duration: total }, 0)
  return { tl, total }
}
