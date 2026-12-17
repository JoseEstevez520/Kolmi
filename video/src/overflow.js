// The overflow check: with every scene laid out (hidden ones still have a box), list the parts
// that leave the frame's safe area or a scene that is taller than the frame. The result is
// read by the worker before it spends a render, and a part is named by scene and position so the
// model can be told which one to shorten.
const FRAME = { width: 1280, height: 720 }
const SAFE = { x: 96, y: 72 }

export function measureOverflow(root) {
  const frame = root.getBoundingClientRect()
  const found = []
  root.querySelectorAll('[data-scene]').forEach((scene, i) => {
    const sceneBox = scene.getBoundingClientRect()
    if (scene.scrollHeight > scene.clientHeight + 1) {
      found.push({ scene: i + 1, part: null, reason: `the scene's content is ${scene.scrollHeight - scene.clientHeight}px too tall` })
    }
    scene.querySelectorAll(':scope > [data-part]').forEach((part, j) => {
      const box = part.getBoundingClientRect()
      const left = box.left - frame.left
      const top = box.top - frame.top
      const right = box.right - frame.left
      const bottom = box.bottom - frame.top
      const wide = part.scrollWidth > part.clientWidth + 1
      if (wide || right > FRAME.width - SAFE.x + 1 || left < SAFE.x - 1 || top < SAFE.y - 1 || bottom > FRAME.height - SAFE.y + 1) {
        found.push({ scene: i + 1, part: j + 1, reason: wide ? 'its content is wider than the frame' : 'it leaves the safe area of the frame' })
      }
    })
    void sceneBox
  })
  return found
}
